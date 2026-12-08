from datetime import datetime, timedelta, timezone as dt_timezone
from decimal import Decimal
from django.core.management.base import BaseCommand, CommandError
from monitoring.models import Device, Measurement, Passport, Tag


class Command(BaseCommand):
    def handle(self, *args, **options):
        if Measurement.objects.exists():
            raise CommandError("У базі вже є вимірювання; повторне наповнення відхилено")

        d1, _ = Device.objects.get_or_create(
            serial="GH-01",
            defaults={"name": "Теплиця скло"},
        )
        d2, _ = Device.objects.get_or_create(
            serial="GH-02",
            defaults={"name": "Теплиця плівка"},
        )
        d3, _ = Device.objects.get_or_create(
            serial="GH-03",
            defaults={"name": "Двір"},
        )

        Passport.objects.get_or_create(
            device=d1,
            defaults={"location": "Секція А, скляне накриття"},
        )
        Passport.objects.get_or_create(
            device=d2,
            defaults={"location": "Секція Б, плівкове накриття"},
        )

        tag_temp, _ = Tag.objects.get_or_create(name="Температура")
        tag_gh, _ = Tag.objects.get_or_create(name="Теплиця")
        tag_out, _ = Tag.objects.get_or_create(name="Зовнішній")

        d1.tags.set([tag_temp, tag_gh])
        d2.tags.set([tag_temp, tag_gh])
        d3.tags.set([tag_out])

        base_time = datetime(2026, 10, 20, 9, 0, tzinfo=dt_timezone.utc)
        series = [
            (d1, ["24.00", "32.00"]),
            (d2, ["22.00", "25.00", "27.00", "29.00", "31.00", "33.00", "35.00", "38.00"]),
        ]
        step = 0
        for device, values in series:
            for val in values:
                Measurement.objects.create(
                    device=device,
                    temperature=Decimal(val),
                    measured_at=base_time + timedelta(hours=step),
                )
                step += 1

        self.stdout.write(
            f"Device={Device.objects.count()} Passport={Passport.objects.count()} "
            f"Tag={Tag.objects.count()} Measurement={Measurement.objects.count()}"
        )