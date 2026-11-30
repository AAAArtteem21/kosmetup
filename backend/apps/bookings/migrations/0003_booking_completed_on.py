from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("bookings", "0002_booking_contact_method_booking_contact_value"),
    ]

    operations = [
        migrations.AddField(
            model_name="booking",
            name="completed_on",
            field=models.DateField(blank=True, null=True),
        ),
    ]
