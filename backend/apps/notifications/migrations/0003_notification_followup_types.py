from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("notifications", "0002_notification_unique_booking_reminder"),
    ]

    operations = [
        migrations.AlterField(
            model_name="notification",
            name="notification_type",
            field=models.CharField(
                choices=[
                    ("booking_created", "Booking created"),
                    ("booking_confirmed", "Booking confirmed"),
                    ("booking_cancelled", "Booking cancelled"),
                    ("booking_reminder", "Booking reminder"),
                    ("reschedule_requested", "Reschedule requested"),
                    ("waitlist_opening", "Waitlist opening"),
                ],
                max_length=20,
            ),
        ),
    ]
