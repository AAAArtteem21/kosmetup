from rest_framework import serializers
from decimal import Decimal
from apps.users.models import Client
from .models import Service


class ServiceSerializer(serializers.ModelSerializer):
    image = serializers.FileField(required=False, allow_empty_file=False, use_url=True)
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

    def validate_image(self, image):
        if image.size > 8 * 1024 * 1024:
            raise serializers.ValidationError("Фото должно быть меньше 8 МБ.")
        if (image.name.rsplit(".", 1)[-1].lower() if "." in image.name else "") not in {"jpg", "jpeg", "png", "webp"}:
            raise serializers.ValidationError("Поддерживаются JPG, PNG и WebP.")
        return image
