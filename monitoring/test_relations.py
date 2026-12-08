from datetime import datetime, timezone as dt_timezone
from decimal import Decimal
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, connection, transaction
from django.db.models import Avg, Count, ProtectedError
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from monitoring.models import Device, Measurement, Passport, Tag


class RelationsAndQueriesTests(TestCase):
    def setUp(self):
        call_command("seed_demo")
        self.d1 = Device.objects.get(serial="GH-01")
        self.d2 = Device.objects.get(serial="GH-02")
        self.d3 = Device.objects.get(serial="GH-03")

    def test_seed_counts_and_averages(self):
        self.assertEqual(Device.objects.count(), 3)
        self.assertEqual(Passport.objects.count(), 2)
        self.assertEqual(Tag.objects.count(), 3)
        self.assertEqual(Measurement.objects.count(), 10)

        avg1 = self.d1.measurements.aggregate(mean=Avg("temperature"))["mean"]
        avg2 = self.d2.measurements.aggregate(mean=Avg("temperature"))["mean"]
        avg3 = self.d3.measurements.aggregate(mean=Avg("temperature"))["mean"]

        self.assertEqual(avg1, Decimal("28.00"))
        self.assertEqual(avg2, Decimal("30.00"))
        self.assertIsNone(avg3)
        self.assertEqual(Measurement.objects.filter(temperature__gt=Decimal("30.00")).count(), 5)

    def test_crud_update_refresh_and_delete(self):
        temp_m = Measurement.objects.create(
            device=self.d1,
            temperature=Decimal("26.50"),
            measured_at=datetime(2026, 10, 21, 12, 0, tzinfo=dt_timezone.utc),
        )
        self.assertEqual(self.d1.measurements.count(), 3)

        Measurement.objects.filter(pk=temp_m.pk).update(temperature=Decimal("27.50"))
        temp_m.refresh_from_db()
        self.assertEqual(temp_m.temperature, Decimal("27.50"))

        temp_m.delete()
        self.assertEqual(self.d1.measurements.count(), 2)

    def test_protect_and_cascade_deletion(self):
        with self.assertRaises(ProtectedError):
            self.d1.delete()
        self.assertEqual(Device.objects.count(), 3)
        self.assertEqual(Measurement.objects.count(), 10)

        temp_dev = Device.objects.create(name="Тимчасовий", serial="TMP-99")
        Passport.objects.create(device=temp_dev, location="Тестовий бокс")
        self.assertEqual(Passport.objects.count(), 3)

        temp_dev.delete()
        self.assertEqual(Passport.objects.count(), 2)

    def test_validators_and_db_check_constraint(self):
        bad_m = Measurement(device=self.d1, temperature=Decimal("151.00"))
        with self.assertRaises(ValidationError):
            bad_m.full_clean()

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Measurement.objects.create(device=self.d1, temperature=Decimal("-81.00"))
        self.assertEqual(Measurement.objects.count(), 10)

    def test_lazy_queryset_and_m2m_distinct(self):
        with CaptureQueriesContext(connection) as ctx:
            qs = Device.objects.filter(tags__name__in=["Температура", "Теплиця"])
            self.assertEqual(len(ctx), 0)
            raw_list = list(qs)
            self.assertEqual(len(ctx), 1)
            distinct_list = list(qs.distinct())
            self.assertEqual(len(distinct_list), 2)
            self.assertGreaterEqual(len(raw_list), len(distinct_list))

    def test_index_annotate_single_query_and_no_data_label(self):
        with CaptureQueriesContext(connection) as ctx:
            annotated = list(
                Device.objects.annotate(
                    n=Count("measurements"),
                    mean=Avg("measurements__temperature"),
                ).order_by("serial")
            )
            self.assertEqual(len(ctx), 1)
            self.assertEqual(len(annotated), 3)

        resp = self.client.get(reverse("monitoring:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "28,00 °C")
        self.assertContains(resp, "30,00 °C")
        self.assertContains(resp, "немає даних")