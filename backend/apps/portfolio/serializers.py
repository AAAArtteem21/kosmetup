from rest_framework import serializers

from apps.services.validators import validate_uploaded_image, validate_uploaded_video
from .models import PortfolioWork


class PortfolioWorkSerializer(serializers.ModelSerializer):
    image = serializers.FileField(use_url=True, required=False, allow_null=True)
    video = serializers.FileField(use_url=True, required=False, allow_null=True)
    media_type = serializers.SerializerMethodField()
    likes_count = serializers.IntegerField(read_only=True)
    is_liked = serializers.SerializerMethodField()

    class Meta:
        model = PortfolioWork
        fields = [
            "id",
            "image",
            "video",
            "media_type",
            "title",
            "caption",
            "views_count",
            "likes_count",
            "is_liked",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "media_type",
            "views_count",
            "likes_count",
            "is_liked",
            "created_at",
        ]

    def get_media_type(self, obj) -> str:
        return obj.media_type

    def get_is_liked(self, obj) -> bool:
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.liked_by.filter(pk=request.user.pk).exists())

    def validate_image(self, image):
        if not image:
            return image
        return validate_uploaded_image(image)

    def validate_video(self, video):
        if not video:
            return video
        return validate_uploaded_video(video)

    def validate(self, attrs):
        media_changed = self.instance is None or "image" in attrs or "video" in attrs
        if media_changed:
            image = attrs.get("image", getattr(self.instance, "image", None))
            video = attrs.get("video", getattr(self.instance, "video", None))
            if not image and not video:
                raise serializers.ValidationError("Загрузите фото или видео работы.")
            if image and video:
                raise serializers.ValidationError("Укажите что-то одно: фото или видео.")
        return attrs
