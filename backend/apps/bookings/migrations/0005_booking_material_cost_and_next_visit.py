from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("bookings", "0004_expense_waitlist_and_visit_followup"),
        ("services", "0003_service_material_cost"),
    ]

    operations = [
        migrations.AddField(
            model_name="booking",
            name="material_cost",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name="booking",
            name="next_visit_date",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddConstraint(
            model_name="booking",
            constraint=models.CheckConstraint(
                condition=models.Q(("material_cost__gte", 0)),
                name="booking_material_cost_non_negative",
            ),
        ),
    ]
