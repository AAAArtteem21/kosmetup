from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("services", "0002_service_contraindications"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="material_cost",
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=models.Q(("material_cost__gte", 0)),
                name="service_material_cost_non_negative",
            ),
        ),
    ]
