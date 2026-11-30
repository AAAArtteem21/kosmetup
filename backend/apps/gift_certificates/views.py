import secrets

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.viewsets import ModelViewSet

from apps.services.permissions import IsClient, IsCosmetologist

from .models import GiftCertificateOrder
from .serializers import GiftCertificateOrderSerializer


class GiftCertificateOrderViewSet(ModelViewSet):
    serializer_class = GiftCertificateOrderSerializer
    http_method_names = ["get", "post", "head", "options"]

    def get_permissions(self):
        if self.action == "create":
            return [IsClient()]
        if self.action == "issue":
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
            order.save(update_fields=["status", "code", "issued_at"])
        return Response(self.get_serializer(order).data, status=status.HTTP_200_OK)
