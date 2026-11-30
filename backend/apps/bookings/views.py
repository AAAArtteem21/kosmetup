from rest_framework.viewsets import ModelViewSet
from .serializers import BookingSerializer
from apps.services.permissions import IsCosmetologist, IsClient
from rest_framework.permissions import IsAuthenticated
from .models import Booking
from rest_framework import serializers, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from apps.notifications.services import create_notification
from apps.notifications.models import Notification
from django.db import transaction
from django.db.models import Sum, Count, Avg
from decimal import Decimal
from datetime import date
from apps.users.models import Client
from apps.notifications.tasks import send_notification


class BookingViewSet(ModelViewSet):
    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    http_method_names = ["get", "post", "put", "patch", "head", "options"]

    def get_permissions(self):
        cosmetologist_actions = [
            "update",
            "partial_update",
            "confirm",
            "complete",
            "statistics",
            "popular_services",
            "revenue",
        ]

        if self.action in cosmetologist_actions:
            return [IsCosmetologist()]

        if self.action == "create":
            return [IsClient()]

        return [IsAuthenticated()]

    def get_queryset(self):
        if (
            self.request.user.is_authenticated
            and self.request.user.role == "cosmetologist"
        ):
            return Booking.objects.all()

        return Booking.objects.filter(client=self.request.user)

    def perform_create(self, serializer):
        with transaction.atomic():
            booking = serializer.save(client=self.request.user)

            notification = create_notification(
                recipient=self.request.user,
                booking=booking,
                notification_type=Notification.NotificationType.BOOKING_CREATED,
                message="Ваша запись создана",
            )

            transaction.on_commit(
                lambda: send_notification.delay(str(notification.id))
            )

    @action(detail=True, methods=['post'], permission_classes=[IsCosmetologist])
    def confirm(self, request, pk=None):
        with transaction.atomic():
            booking = get_object_or_404(
                self.get_queryset().select_for_update(), pk=pk
            )
            if booking.status != Booking.Status.PENDING:
                raise serializers.ValidationError(
                    "You cannot confirm a booking that is not pending."
                )
            booking.status = Booking.Status.CONFIRMED
            booking.save(update_fields=["status", "updated_at"])
            notification = create_notification(
                recipient=booking.client,
                booking=booking,
                notification_type=Notification.NotificationType.BOOKING_CONFIRMED,
                message="Ваша запись подтверждена.",
            )

            transaction.on_commit(
                lambda: send_notification.delay(str(notification.id))
            )

        return Response(status=status.HTTP_200_OK)

    @action(detail=True, methods=['post'], permission_classes=[IsAuthenticated])
    def cancel(self, request, pk=None):
        with transaction.atomic():
            booking = get_object_or_404(
                self.get_queryset().select_for_update(), pk=pk
            )
            if booking.status == Booking.Status.COMPLETED or booking.status == Booking.Status.CANCELLED:
                raise serializers.ValidationError(
                    "You cannot cancel a booking in status completed or cancelled"
                )
            booking.status = Booking.Status.CANCELLED
            booking.save(update_fields=["status", "updated_at"])
            notification = create_notification(
                recipient=booking.client,
                booking=booking,
                notification_type=Notification.NotificationType.BOOKING_CANCELLED,
                message="Ваша запись отменена.",
            )

            transaction.on_commit(
                lambda: send_notification.delay(str(notification.id))
            )

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'], permission_classes=[IsCosmetologist])
    def complete(self, request, pk=None):
        with transaction.atomic():
            booking = get_object_or_404(
                self.get_queryset().select_for_update(), pk=pk
            )
            if booking.status != Booking.Status.CONFIRMED:
                raise serializers.ValidationError(
                    "You can complete only a confirmed booking."
                )
            booking.status = Booking.Status.COMPLETED
            booking.save(update_fields=["status", "updated_at"])

        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=False, methods=["get"], permission_classes=[IsAuthenticated])
    def my_history(self, request):
        if request.user.role == Client.Role.COSMETOLOGIST:
            raise serializers.ValidationError(
                "Only clients can view their history."
            )

        bookings = Booking.objects.filter(
            client=request.user
        ).order_by("-date", "-start_time")

        status_filter = request.query_params.get("status")

        if status_filter:
            valid_statuses = Booking.Status.values

            if status_filter not in valid_statuses:
                raise serializers.ValidationError({
                    "status": "Invalid booking status."
                })

            bookings = bookings.filter(status=status_filter)

        serializer = self.get_serializer(bookings, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsCosmetologist])
    def statistics(self, request):
        booking = Booking.objects.all()
        total_bookings = booking.count()
        completed_bookings = booking.filter(status=Booking.Status.COMPLETED).count()
        canceled_bookings = booking.filter(status=Booking.Status.CANCELLED).count()
        pending_bookings = booking.filter(status=Booking.Status.PENDING).count()
        confirmed_bookings = booking.filter(status=Booking.Status.CONFIRMED).count()
        total_revenue = booking.filter(
            status=Booking.Status.COMPLETED
        ).aggregate(
            total_sum=Sum("total_price")
        )["total_sum"] or Decimal("0.00")

        return Response({
            "total_bookings": total_bookings,
            "total_clients": booking.values("client_id").distinct().count(),
            "completed_bookings": completed_bookings,
            "canceled_bookings": canceled_bookings,
            "pending_bookings": pending_bookings,
            "confirmed_bookings": confirmed_bookings,
            "total_revenue": total_revenue,
            }
        )

    @action(detail=False, methods=["get"], permission_classes=[IsCosmetologist])
    def popular_services(self, request):
        top_booking = Booking.objects.filter(
            status=Booking.Status.COMPLETED
        ).values(
            "service__name"
        ).annotate(
            booking_count=Count("id")
        ).order_by("-booking_count")[:5]

        return Response(top_booking)

    @action(detail=False, methods=["get"], permission_classes=[IsCosmetologist])
    def revenue(self, request):
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        try:
            if date_from:
                date_from = date.fromisoformat(date_from)

            if date_to:
                date_to = date.fromisoformat(date_to)

        except ValueError:
            raise serializers.ValidationError(
                "Invalid date format. Use YYYY-MM-DD."
            )

        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError(
                "date_from cannot be later than date_to."
            )

        booking = Booking.objects.filter(
            status=Booking.Status.COMPLETED
        )

        if date_from:
            booking = booking.filter(date__gte=date_from)

        if date_to:
            booking = booking.filter(date__lte=date_to)

        statistics = booking.aggregate(
            total_revenue=Sum("total_price"),
            average_check=Avg("total_price"),
        )

        total_revenue = statistics["total_revenue"] or Decimal("0.00")
        average_check = statistics["average_check"] or Decimal("0.00")
        completed_bookings = booking.count()

        return Response({
            "total_revenue": total_revenue,
            "average_check": average_check,
            "completed_bookings": completed_bookings,
        })
