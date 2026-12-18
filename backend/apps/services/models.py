from django.db import models
from apps.users.models import Client
import uuid
from django.db.models import Q


class Service(models.Model):
    PRICE_NOTE = "Цена зависит от препарата — уточните у косметолога лично"
    DEFAULT_PRICE_UNIT = "за процедуру"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False,
    )
    name = models.CharField(max_length=100)
    description = models.TextField()
    contraindications = models.TextField(blank=True)
    image = models.FileField(upload_to="services/%Y/%m/", blank=True)
    price_min = models.DecimalField(max_digits=12, decimal_places=2)
    price_max = models.DecimalField(max_digits=12, decimal_places=2)
    price_unit = models.CharField(max_length=50, default=DEFAULT_PRICE_UNIT)
    material_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    duration_minutes = models.PositiveIntegerField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(price_min__gte=0),
                name="service_price_min_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(price_max__gte=models.F("price_min")),
                name="service_price_range_valid",
            ),
            models.CheckConstraint(
                condition=Q(material_cost__gte=0),
                name="service_material_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__gt=0),
                name="service_duration_positive",
            ),
        ]
