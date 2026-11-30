from rest_framework import serializers

from .models import GiftCertificateOrder


class GiftCertificateOrderSerializer(serializers.ModelSerializer):
    buyer_name = serializers.SerializerMethodField()
    buyer_email = serializers.EmailField(source="buyer.email", read_only=True)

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
            "created_at",
            "issued_at",
        ]
        read_only_fields = [
            "id", "buyer", "buyer_name", "status", "code", "created_at", "issued_at",
        ]
        extra_kwargs = {
            "amount": {"min_value": 500, "max_value": 30000},
            "recipient_name": {"required": True},
            "recipient_email": {"required": True},
            "message": {"required": False, "allow_blank": True},
        }

    def get_buyer_name(self, order):
        return order.buyer.get_full_name() or order.buyer.username
