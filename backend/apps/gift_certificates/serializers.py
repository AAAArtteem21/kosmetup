from django.utils import timezone
from rest_framework import serializers

from .models import GiftCertificateOrder


class GiftCertificateOrderSerializer(serializers.ModelSerializer):
    buyer_name = serializers.SerializerMethodField()
    buyer_email = serializers.EmailField(source="buyer.email", read_only=True)
    is_expired = serializers.SerializerMethodField()
    is_usable = serializers.SerializerMethodField()

    class Meta:
        model = GiftCertificateOrder
        fields = [
            "id",
            "buyer",
            "buyer_name",
            "buyer_email",
            "amount",
            "recipient_name",
            "recipient_email",
            "message",
            "status",
            "code",
            "expires_at",
            "redeemed_at",
            "is_expired",
            "is_usable",
            "created_at",
            "issued_at",
        ]
        read_only_fields = [
            "id", "buyer", "buyer_name", "status", "code", "created_at", "issued_at",
            "expires_at", "redeemed_at", "is_expired", "is_usable",
        ]
        extra_kwargs = {
            "amount": {"min_value": 500, "max_value": 30000},
            "recipient_name": {"required": True},
            "recipient_email": {"required": True},
            "message": {"required": False, "allow_blank": True},
        }

    def get_buyer_name(self, order):
        return order.buyer.get_full_name() or order.buyer.username

    def get_is_expired(self, order):
        return bool(order.expires_at and timezone.now() >= order.expires_at)

    def get_is_usable(self, order):
        return bool(
            order.status == GiftCertificateOrder.Status.ISSUED
            and order.code
            and not self.get_is_expired(order)
        )
