from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .models import Device

User = get_user_model()


class MonitoringViewsAndSearchTests(TestCase):
    def setUp(self):
        self.d1 = Device.objects.create(name="Теплиця скло", serial="GH-01")
        self.d2 = Device.objects.create(name="Теплиця плівка", serial="GH-02")
        self.d3 = Device.objects.create(name="Двір", serial="GH-03")

    def test_index_and_detail_status_codes(self):
        resp_index = self.client.get(reverse("monitoring:index"))
        self.assertEqual(resp_index.status_code, 200)
        self.assertContains(resp_index, "Теплиця скло")
        self.assertContains(resp_index, "GH-03")

        resp_detail = self.client.get(reverse("monitoring:detail", kwargs={"pk": self.d1.pk}))
        self.assertEqual(resp_detail.status_code, 200)
        self.assertContains(resp_detail, "Теплиця скло")
        self.assertContains(resp_detail, "GH-01")

    def test_not_found_and_method_not_allowed(self):
        self.assertEqual(self.client.get("/devices/999/").status_code, 404)
        self.assertEqual(self.client.get("/devices/wrong/").status_code, 404)
        self.assertEqual(self.client.post(reverse("monitoring:index")).status_code, 405)
        self.assertEqual(Device.objects.count(), 3)

    def test_search_query_cases(self):
        resp_match = self.client.get(reverse("monitoring:index"), {"q": "Теплиця"})
        self.assertEqual(resp_match.status_code, 200)
        self.assertContains(resp_match, "GH-01")
        self.assertContains(resp_match, "GH-02")
        self.assertNotContains(resp_match, "GH-03")

        resp_empty_q = self.client.get(reverse("monitoring:index"), {"q": ""})
        self.assertContains(resp_empty_q, "GH-01")
        self.assertContains(resp_empty_q, "GH-02")
        self.assertContains(resp_empty_q, "GH-03")

        resp_no_match = self.client.get(reverse("monitoring:index"), {"q": "Підвал"})
        self.assertContains(resp_no_match, "Пристроїв немає")
        self.assertEqual(Device.objects.count(), 3)

    def test_empty_database_and_html_escaping(self):
        Device.objects.all().delete()
        resp = self.client.get(reverse("monitoring:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Пристроїв немає")

        Device.objects.create(name="<script>alert(1)</script>", serial="XSS-01")
        resp_xss = self.client.get(reverse("monitoring:index"))
        self.assertNotContains(resp_xss, "<script>alert(1)</script>")
        self.assertContains(resp_xss, "&lt;script&gt;alert(1)&lt;/script&gt;")


class AdminAndPermissionsTests(TestCase):
    def setUp(self):
        self.superuser = User.objects.create_superuser(
            username="admin_test",
            email="admin@example.com",
            password=None,
        )
        self.regular_user = User.objects.create_user(
            username="user_regular",
            password=None,
            is_active=True,
            is_staff=False,
        )
        self.staff_no_perms = User.objects.create_user(
            username="user_staff",
            password=None,
            is_active=True,
            is_staff=True,
        )

    def test_admin_device_creation_and_duplicate_serial(self):
        self.client.force_login(self.superuser)
        add_url = reverse("admin:monitoring_device_add")

        resp1 = self.client.post(add_url, {"name": "Теплиця скло", "serial": "GH-01"})
        self.assertEqual(resp1.status_code, 302)
        self.assertEqual(Device.objects.count(), 1)

        resp_dup = self.client.post(add_url, {"name": "Дубль", "serial": "GH-01"})
        self.assertEqual(resp_dup.status_code, 200)
        self.assertEqual(Device.objects.count(), 1)

    def test_access_levels(self):
        admin_index = reverse("admin:index")
        device_changelist = reverse("admin:monitoring_device_changelist")

        self.client.force_login(self.regular_user)
        self.assertEqual(self.client.get(admin_index).status_code, 302)
        self.assertEqual(self.client.get(device_changelist).status_code, 302)

        self.client.force_login(self.staff_no_perms)
        self.assertEqual(self.client.get(admin_index).status_code, 200)
        self.assertEqual(self.client.get(device_changelist).status_code, 403)