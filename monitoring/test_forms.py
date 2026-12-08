from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
import re
from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone
from monitoring.models import Device, Measurement

User = get_user_model()


class MeasurementFormAndAccessTests(TestCase):
    def setUp(self):
        self.user_a = User.objects.create_user(username="operator_a", password=None, is_staff=True)
        self.user_b = User.objects.create_user(username="operator_b", password=None, is_staff=True)
        self.device_a = Device.objects.create(name="Теплиця скло", serial="GH-01", owner=self.user_a)
        self.device_b = Device.objects.create(name="Теплиця плівка", serial="GH-02", owner=self.user_b)
        self.device_unowned = Device.objects.create(name="Двір", serial="GH-03", owner=None)
        self.url = reverse("monitoring:measurement_new")

    def _payload(self, device_id, temp="24.50", measured_at=None):
        ts = measured_at or (timezone.localtime(timezone.now()) - timedelta(minutes=5))
        return {
            "device": str(device_id),
            "temperature": temp,
            "measured_at": ts.strftime("%Y-%m-%d %H:%M:%S"),
        }

    def test_anonymous_get_and_post_redirect_to_login(self):
        resp_get = self.client.get(self.url)
        self.assertRedirects(resp_get, f"/admin/login/?next={self.url}", fetch_redirect_response=False)

        resp_post = self.client.post(self.url, self._payload(self.device_a.pk))
        self.assertRedirects(resp_post, f"/admin/login/?next={self.url}", fetch_redirect_response=False)
        self.assertEqual(Measurement.objects.count(), 0)

    def test_get_shows_only_owned_devices_without_modifying_db(self):
        self.client.force_login(self.user_a)
        resp = self.client.get(self.url)
        self.assertEqual(resp.status_code, 200)
        qs = resp.context["form"].fields["device"].queryset
        self.assertEqual(list(qs), [self.device_a])
        self.assertEqual(Measurement.objects.count(), 0)

    def test_two_users_ownership_and_unowned_device_enforcement(self):
        self.client.force_login(self.user_a)
        resp_ok = self.client.post(self.url, self._payload(self.device_a.pk, "26.00"))
        self.assertRedirects(resp_ok, reverse("monitoring:detail", kwargs={"pk": self.device_a.pk}))
        self.assertEqual(Measurement.objects.count(), 1)
        self.assertEqual(self.device_a.measurements.count(), 1)

        self.client.force_login(self.user_b)
        resp_foreign = self.client.post(self.url, self._payload(self.device_a.pk, "27.00"))
        self.assertEqual(resp_foreign.status_code, 200)
        self.assertIn("device", resp_foreign.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), 1)
        self.assertEqual(self.device_a.measurements.count(), 1)

        resp_unowned = self.client.post(self.url, self._payload(self.device_unowned.pk, "22.00"))
        self.assertEqual(resp_unowned.status_code, 200)
        self.assertIn("device", resp_unowned.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), 1)

        resp_unknown = self.client.post(self.url, self._payload(9999, "22.00"))
        self.assertEqual(resp_unknown.status_code, 200)
        self.assertIn("device", resp_unknown.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), 1)

    def test_empty_bound_post_and_invalid_temperature(self):
        self.client.force_login(self.user_a)
        resp_empty = self.client.post(self.url, {})
        self.assertEqual(resp_empty.status_code, 200)
        form_empty = resp_empty.context["form"]
        self.assertTrue(form_empty.is_bound)
        self.assertIn("device", form_empty.errors)
        self.assertIn("temperature", form_empty.errors)
        self.assertEqual(Measurement.objects.count(), 0)

        resp_high = self.client.post(self.url, self._payload(self.device_a.pk, "151.00"))
        self.assertEqual(resp_high.status_code, 200)
        self.assertIn("temperature", resp_high.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), 0)

    def test_csrf_enforcement(self):
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.user_a)

        resp_no_token = csrf_client.post(self.url, self._payload(self.device_a.pk, "23.50"))
        self.assertEqual(resp_no_token.status_code, 403)
        self.assertEqual(Measurement.objects.count(), 0)

        resp_form = csrf_client.get(self.url)
        match = re.search(r'name="csrfmiddlewaretoken" value="([^"]+)"', resp_form.content.decode())
        self.assertIsNotNone(match)
        token = match.group(1)

        payload_with_token = self._payload(self.device_a.pk, "23.50")
        payload_with_token["csrfmiddlewaretoken"] = token
        resp_valid = csrf_client.post(self.url, payload_with_token)
        self.assertEqual(resp_valid.status_code, 302)
        self.assertEqual(Measurement.objects.count(), 1)

        payload_foreign_token = self._payload(self.device_b.pk, "23.50")
        payload_foreign_token["csrfmiddlewaretoken"] = token
        resp_foreign_token = csrf_client.post(self.url, payload_foreign_token)
        self.assertEqual(resp_foreign_token.status_code, 200)
        self.assertEqual(Measurement.objects.count(), 1)

    def test_temperature_boundaries_and_put_disallowed(self):
        self.client.force_login(self.user_a)
        for boundary in ("-80.00", "150.00"):
            with self.subTest(boundary=boundary):
                resp = self.client.post(self.url, self._payload(self.device_a.pk, boundary))
                self.assertEqual(resp.status_code, 302)
                self.assertTrue(
                    Measurement.objects.filter(device=self.device_a, temperature=Decimal(boundary)).exists()
                )

        resp_put = self.client.put(self.url, self._payload(self.device_a.pk, "25.00"))
        self.assertEqual(resp_put.status_code, 405)
        self.assertEqual(Measurement.objects.count(), 2)

    def test_aware_datetime_ordering_and_owner_protect(self):
        t_early = datetime(2026, 10, 20, 8, 0, tzinfo=dt_timezone.utc)
        t_late = datetime(2026, 10, 20, 14, 30, tzinfo=dt_timezone.utc)
        m1 = Measurement.objects.create(device=self.device_a, temperature=Decimal("21.00"), measured_at=t_early)
        m2 = Measurement.objects.create(device=self.device_a, temperature=Decimal("29.00"), measured_at=t_late)

        resp = self.client.get(reverse("monitoring:detail", kwargs={"pk": self.device_a.pk}))
        self.assertEqual(list(resp.context["measurements"]), [m2, m1])

        with self.assertRaises(ProtectedError):
            self.user_a.delete()

    def test_extra_criterion_future_and_past_measured_at(self):
        self.client.force_login(self.user_a)
        future_ts = timezone.localtime(timezone.now()) + timedelta(days=1)
        resp_future = self.client.post(self.url, self._payload(self.device_a.pk, "25.00", measured_at=future_ts))
        self.assertEqual(resp_future.status_code, 200)
        self.assertIn("measured_at", resp_future.context["form"].errors)
        self.assertEqual(Measurement.objects.count(), 0)

        past_ts = timezone.localtime(timezone.now()) - timedelta(days=1)
        resp_past = self.client.post(self.url, self._payload(self.device_a.pk, "25.00", measured_at=past_ts))
        self.assertEqual(resp_past.status_code, 302)
        self.assertEqual(Measurement.objects.count(), 1)