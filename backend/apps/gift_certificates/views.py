import logging
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from apps.bookings.models import Booking
from apps.services.permissions import IsClient, IsCosmetologist

from .models import GiftCertificateOrder
from .serializers import GiftCertificateOrderSerializer

logger = logging.getLogger(__name__)


def send_certificate_email(order):
    expires_label = (
        timezone.localtime(order.expires_at).strftime("%d.%m.%Y")
        if order.expires_at else "—"
    )
    message = (
        f"Здравствуйте, {order.recipient_name}!\n\n"
        f"Вам подарен сертификат на услуги косметологии {settings.STUDIO_INFO['name']} "
        f"на сумму {order.amount} ₴.\n"
        f"Код сертификата: {order.code}\n"
        f"Действует до: {expires_label}\n"
    )
    if order.message:
        message += f"\nПожелание: {order.message}\n"
    message += (
        "\nНазовите код косметологу после процедуры — сертификат зачтётся в оплату визита.\n"
        f"Запись и контакты: {settings.FRONTEND_URL}\n"
    )
    try:
        send_mail(
            subject=f"Zakolyuka — подарочный сертификат на {order.amount} ₴",
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[order.recipient_email],
            fail_silently=False,
        )
    except Exception as exc:  # pragma: no cover - depends on SMTP
        logger.warning("Could not send certificate email to %s: %s", order.recipient_email, exc)


class GiftCertificateOrderViewSet(ModelViewSet):
    serializer_class = GiftCertificateOrderSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsClient()]
        if self.action in {"issue", "redeem", "lookup"}:
            return [IsCosmetologist()]
        return [IsAuthenticated()]

    def get_queryset(self):
        orders = GiftCertificateOrder.objects.select_related("buyer")
        if self.request.user.role == "cosmetologist":
            return orders
        return orders.filter(buyer=self.request.user)

    def perform_create(self, serializer):
        serializer.save(buyer=self.request.user)

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        with transaction.atomic():
            order = get_object_or_404(
                self.get_queryset().select_for_update(),
                pk=pk,
            )
            if order.status != GiftCertificateOrder.Status.REQUESTED:
                raise ValidationError("This certificate has already been issued.")
            order.status = GiftCertificateOrder.Status.ISSUED
            order.code = f"ZAK-{secrets.token_hex(5).upper()}"
            order.issued_at = timezone.now()
            order.expires_at = order.issued_at + timedelta(
                days=settings.GIFT_CERTIFICATE_VALID_DAYS
            )
            order.save(update_fields=["status", "code", "issued_at", "expires_at"])
        send_certificate_email(order)
        return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)

    @action(detail=False, methods=["get"])
    def lookup(self, request):
        code = (request.query_params.get("code") or "").strip().upper()
        if not code:
            raise ValidationError({"code": "Укажите код сертификата."})
        order = GiftCertificateOrder.objects.filter(code=code).select_related("buyer").first()
        if not order:
            raise ValidationError({"code": "Сертификат с таким кодом не найден."})
        return Response(self.get_serializer(order).data)

    @action(detail=False, methods=["post"])
    def redeem(self, request):
        code = str(request.data.get("code") or "").strip().upper()
        booking_id = request.data.get("booking")
        if not code:
            raise ValidationError({"code": "Укажите код сертификата."})
        if not booking_id:
            raise ValidationError({"booking": "Укажите визит, к которому применяется сертификат."})

        with transaction.atomic():
            order = get_object_or_404(
                GiftCertificateOrder.objects.select_for_update().select_related("buyer"),
                code=code,
            )
            if order.status == GiftCertificateOrder.Status.REDEEMED:
                raise ValidationError("Сертификат уже использован.")
            if order.status != GiftCertificateOrder.Status.ISSUED:
                raise ValidationError("Сертификат ещё не выдан.")
            if order.expires_at and timezone.now() >= order.expires_at:
                raise ValidationError("Срок действия сертификата истёк.")

            booking = get_object_or_404(
                Booking.objects.select_for_update().select_related("client"),
                pk=booking_id,
            )
            if booking.status != Booking.Status.COMPLETED:
                raise ValidationError(
                    "Сертификат применяется после процедуры — завершите визит."
                )
            if booking.certificate_id:
                raise ValidationError("К этому визиту уже применён сертификат.")
            client_email = (booking.client.email or "").strip().lower()
            if (
                booking.client_id != order.buyer_id
                and client_email != order.recipient_email.strip().lower()
            ):
                raise ValidationError(
                    "Сертификат принадлежит другому клиенту: визит должен быть у покупателя "
                    "или получателя сертификата."
                )

            amount_to_apply = min(order.amount, booking.total_price)
            booking.certificate = order
            booking.certificate_amount = amount_to_apply
            booking.save(update_fields=["certificate", "certificate_amount", "updated_at"])

            order.status = GiftCertificateOrder.Status.REDEEMED
            order.redeemed_at = timezone.now()
            order.save(update_fields=["status", "redeemed_at"])

        return Response({
            "certificate": self.get_serializer(order).data,
            "booking": {
                "id": str(booking.pk),
                "total_price": str(booking.total_price),
                "certificate_amount": str(booking.certificate_amount),
                "amount_due": str(max(booking.total_price - booking.certificate_amount, Decimal("0.00"))),
            },
        }, status=status.HTTP_200_OK)
