from rest_framework import serializers

from .models import PortfolioWork


class PortfolioWorkSerializer(serializers.ModelSerializer):
    image = serializers.FileField(use_url=True)
    likes_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = PortfolioWork
        fields = ["id", "image", "title", "caption", "views_count", "likes_count", "is_liked", "created_at"]
        read_only_fields = ["id", "views_count", "likes_count", "is_liked", "created_at"]

    def get_is_liked(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.liked_by.filter(pk=request.user.pk).exists())

    def validate_image(self, image):
        if image.size > 8 * 1024 * 1024:
            raise serializers.ValidationError("Фото должно быть меньше 8 МБ.")
        if (image.name.rsplit(".", 1)[-1].lower() if "." in image.name else "") not in {"jpg", "jpeg", "png", "webp"}:
            raise serializers.ValidationError("Поддерживаются JPG, PNG и WebP.")
        return image

