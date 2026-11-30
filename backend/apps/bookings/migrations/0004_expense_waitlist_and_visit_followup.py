import django.db.models.deletion
import uuid
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("bookings", "0003_booking_completed_on"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("services", "0002_service_contraindications"),
    ]

    operations = [
        migrations.AddField("booking", "client_confirmed", models.BooleanField(default=False)),
        migrations.AddField("booking", "reschedule_requested", models.BooleanField(default=False)),
        migrations.AddField("booking", "cosmetologist_notes", models.TextField(blank=True, max_length=4000)),
        migrations.AddField("booking", "aftercare_instructions", models.TextField(blank=True, max_length=4000)),
        migrations.CreateModel(
            name="Expense",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("date", models.DateField()),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("category", models.CharField(choices=[("materials", "Материалы"), ("rent", "Аренда"), ("equipment", "Оборудование"), ("other", "Другое")], default="other", max_length=20)),
                ("description", models.CharField(blank=True, max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
            ],
            options={"ordering": ["-date", "-created_at"]},
        ),
        migrations.AddConstraint(model_name="expense", constraint=models.CheckConstraint(condition=models.Q(("amount__gt", 0)), name="expense_amount_must_be_positive")),
        migrations.CreateModel(
            name="WaitlistEntry",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("date", models.DateField()),
                ("notified_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("client", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="waitlist_entries", to=settings.AUTH_USER_MODEL)),
                ("service", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="waitlist_entries", to="services.service")),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.AddConstraint(model_name="waitlistentry", constraint=models.UniqueConstraint(fields=("client", "service", "date"), name="unique_client_service_waitlist_date")),
    ]
