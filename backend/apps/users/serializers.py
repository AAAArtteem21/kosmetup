from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils import timezone
from rest_framework import serializers

from .models import Client, StudioProfile


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    consent_accepted = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        model = Client
        fields = (
            "username", "email", "password", "first_name", "last_name",
            "consent_accepted",
        )

    def validate_password(self, value):
        user = Client(
            username=self.initial_data.get("username", ""),
            email=self.initial_data.get("email", ""),
        )
        try:
            validate_password(value, user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return value

    def create(self, validated_data):
        consent_accepted = validated_data.pop("consent_accepted", False)
        user = Client.objects.create_user(**validated_data)
        if consent_accepted:
            user.consent_accepted_at = timezone.now()
            user.save(update_fields=["consent_accepted_at"])
        return user


class ClientSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = (
            "id", "username", "email", "first_name", "last_name", "role",
            "care_notes", "telegram_chat_id", "email_verified",
            "consent_accepted_at", "created_at",
        )
        read_only_fields = fields

    def get_email_verified(self, user):
        return user.email_verified_at is not None


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ("email", "first_name", "last_name", "care_notes", "telegram_chat_id")
        extra_kwargs = {
            "care_notes": {"required": False, "allow_blank": True, "max_length": 2000},
            "telegram_chat_id": {"required": False, "allow_blank": True, "max_length": 64},
        }

    def update(self, instance, validated_data):
        email_changed = (
            "email" in validated_data
            and validated_data["email"].lower() != instance.email.lower()
        )
        instance = super().update(instance, validated_data)
        if email_changed:
            instance.email_verified_at = None
            instance.save(update_fields=["email_verified_at"])
        return instance


class RegistrationResponseSerializer(serializers.Serializer):
    user = ClientSerializer(read_only=True)
    refresh = serializers.CharField(read_only=True)
    access = serializers.CharField(read_only=True)


class StudioInfoSerializer(serializers.Serializer):
    name = serializers.CharField()
    address = serializers.CharField(allow_blank=True)
    phone = serializers.CharField(allow_blank=True)
    email = serializers.EmailField(allow_blank=True)
    instagram = serializers.CharField(allow_blank=True)
    telegram = serializers.CharField(allow_blank=True)
    working_hours = serializers.CharField(allow_blank=True)
    map_url = serializers.CharField(allow_blank=True)
    telegram_bot_username = serializers.CharField(allow_blank=True)
    hero_title = serializers.CharField(allow_blank=True)
    hero_subtitle = serializers.CharField(allow_blank=True)
    services_title = serializers.CharField(allow_blank=True)
    services_empty_text = serializers.CharField(allow_blank=True)
    works_title = serializers.CharField(allow_blank=True)
    works_lead = serializers.CharField(allow_blank=True)
    payment_note = serializers.CharField(allow_blank=True)


STUDIO_EDITABLE_FIELDS = (
    "name",
    "address",
    "phone",
    "email",
    "instagram",
    "telegram",
    "working_hours",
    "map_url",
    "hero_title",
    "hero_subtitle",
    "services_title",
    "services_empty_text",
    "works_title",
    "works_lead",
    "payment_note",
)

STUDIO_FIELD_ALIASES = {
    "hero_text": "hero_subtitle",
    "hero_copy": "hero_subtitle",
    "hero_description": "hero_subtitle",
    "services_empty_message": "services_empty_text",
    "payment_disclaimer": "payment_note",
}


class StudioInfoUpdateSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=False, allow_blank=True, max_length=254)
    name = serializers.CharField(required=False, allow_blank=True, max_length=120)
    address = serializers.CharField(required=False, allow_blank=True, max_length=255)
    phone = serializers.CharField(required=False, allow_blank=True, max_length=64)
    instagram = serializers.CharField(required=False, allow_blank=True, max_length=255)
    telegram = serializers.CharField(required=False, allow_blank=True, max_length=255)
    working_hours = serializers.CharField(required=False, allow_blank=True, max_length=255)
    map_url = serializers.CharField(required=False, allow_blank=True, max_length=500)
    hero_title = serializers.CharField(required=False, allow_blank=True, max_length=160)
    hero_subtitle = serializers.CharField(required=False, allow_blank=True, max_length=2000)
    services_title = serializers.CharField(required=False, allow_blank=True, max_length=160)
    services_empty_text = serializers.CharField(required=False, allow_blank=True, max_length=255)
    works_title = serializers.CharField(required=False, allow_blank=True, max_length=160)
    works_lead = serializers.CharField(required=False, allow_blank=True, max_length=300)
    payment_note = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    class Meta:
        model = StudioProfile
        fields = STUDIO_EDITABLE_FIELDS

    def to_internal_value(self, data):
        if hasattr(data, "copy"):
            data = data.copy()
            for alias, field in STUDIO_FIELD_ALIASES.items():
                if alias in data and field not in data:
                    data[field] = data.get(alias)
        return super().to_internal_value(data)


class PasswordChangeSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True, trim_whitespace=False)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)

    def validate_old_password(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Неверный текущий пароль.")
        return value

    def validate(self, attrs):
        user = self.context["request"].user
        try:
            validate_password(attrs["new_password"], user=user)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"new_password": exc.messages})
        return attrs

    def save(self):
        user = self.context["request"].user
        user.set_password(self.validated_data["new_password"])
        user.save(update_fields=["password"])
        return user


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    new_password = serializers.CharField(write_only=True, trim_whitespace=False)


class EmailVerificationSerializer(serializers.Serializer):
    token = serializers.CharField()
