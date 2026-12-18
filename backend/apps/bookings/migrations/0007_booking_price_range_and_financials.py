from django.db import migrations, models


def fill_booking_price_range(apps, schema_editor):
    Booking = apps.get_model("bookings", "Booking")
    Booking.objects.update(price_max=models.F("total_price"))


class Migration(migrations.Migration):

    dependencies = [
        ("bookings", "0006_booking_certificate_booking_certificate_amount_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="booking",
            name="price_max",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="booking",
            name="price_unit",
            field=models.CharField(default="за процедуру", max_length=50),
        ),
        migrations.AddField(
            model_name="booking",
            name="amount_received",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
        migrations.AddField(
            model_name="booking",
            name="amount_spent",
            field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True),
        ),
        migrations.RunPython(fill_booking_price_range, migrations.RunPython.noop),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.CheckConstraint(
                condition=models.Q(("amount_received__isnull", True)) | models.Q(("amount_received__gte", 0)),
                name="booking_amount_received_non_negative",
            ),
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.CheckConstraint(
                condition=models.Q(("amount_spent__isnull", True)) | models.Q(("amount_spent__gte", 0)),
                name="booking_amount_spent_non_negative",
            ),
        ),
    ]
