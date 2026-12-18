from decimal import Decimal

from django.db import migrations, models


def copy_price_to_range(apps, schema_editor):
    Service = apps.get_model("services", "Service")
    Service.objects.update(price_max=models.F("price_min"))


class Migration(migrations.Migration):

    dependencies = [
        ("services", "0004_service_image"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="service",
            name="service_cost_non_negative",
        ),
        migrations.RenameField(
            model_name="service",
            old_name="cost",
            new_name="price_min",
        ),
        migrations.AddField(
            model_name="service",
            name="price_max",
            field=models.DecimalField(decimal_places=2, default=Decimal("0.00"), max_digits=12),
        ),
        migrations.RunPython(copy_price_to_range, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="service",
            name="price_max",
            field=models.DecimalField(decimal_places=2, max_digits=12),
        ),
        migrations.AddField(
            model_name="service",
            name="price_unit",
            field=models.CharField(default="за процедуру", max_length=50),
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=models.Q(("price_min__gte", 0)),
                name="service_price_min_non_negative",
            ),
        ),
        migrations.AddConstraint(
            model_name="service",
            constraint=models.CheckConstraint(
                condition=models.Q(("price_max__gte", models.F("price_min"))),
                name="service_price_range_valid",
            ),
        ),
    ]
