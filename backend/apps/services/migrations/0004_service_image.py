from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("services", "0003_service_material_cost"),
    ]

    operations = [
        migrations.AddField(
            model_name="service",
            name="image",
            field=models.FileField(blank=True, upload_to="services/%Y/%m/"),
        ),
    ]
