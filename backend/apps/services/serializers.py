from decimal import Decimal

from rest_framework import serializers

from apps.services.models import Service
from apps.services.validators import validate_uploaded_image
from apps.users.models import Client


class ServiceSerializer(serializers.ModelSerializer):
    image = serializers.FileField(required=False, allow_empty_file=False, use_url=True)
    price_min = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    price_max = serializers.DecimalField(
        max_digits=12, decimal_places=2, min_value=Decimal("0.00")
    )
    price_unit = serializers.CharField(
        max_length=50,
        required=False,
        default=Service.DEFAULT_PRICE_UNIT,
        allow_blank=False,
    )
    price_note = serializers.SerializerMethodField()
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
            "image",
            "price_min",
            "price_max",
            "price_unit",
            "price_note",
            "material_cost",
            "duration_minutes",
            "is_active",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "price_note",
            "updated_at",
            "created_at",
            "is_active",
        ]

    def get_price_note(self, service):
        return Service.PRICE_NOTE

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")
        if not request or getattr(request.user, "role", None) != Client.Role.COSMETOLOGIST:
            fields.pop("material_cost", None)
        return fields

    def validate_price_unit(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Укажите единицу цены, например «за процедуру» или «за 1 мл».")
        return value

    def validate(self, attrs):
        price_min = attrs.get(
            "price_min", self.instance.price_min if self.instance else None
        )
        price_max = attrs.get(
            "price_max", self.instance.price_max if self.instance else None
        )
        if price_min is not None and price_max is not None and price_max < price_min:
            raise serializers.ValidationError({
                "price_max": "Максимальная цена не может быть меньше минимальной."
            })
        return attrs

    def validate_image(self, image):
        return validate_uploaded_image(image)
