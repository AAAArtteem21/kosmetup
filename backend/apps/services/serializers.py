from rest_framework import serializers
from decimal import Decimal
from apps.users.models import Client
from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    material_cost = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0"), required=False
    )

    class Meta:
        model = Service
        fields = [
            "id",
            "name",
            "description",
            "contraindications",
            "cost",
            "material_cost",
            "duration_minutes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "updated_at",
            "created_at",
            "is_active",
        ]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if not request or getattr(request.user, "role", None) != Client.Role.COSMETOLOGIST:
            fields.pop("material_cost", None)
        return fields
