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
from django.db.models import Sum, Count, Avg, Q
from decimal import Decimal
from datetime import date, timedelta
from django.utils import timezone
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
            "revenue_chart",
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

    def _filter_date_range(self, bookings):
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        try:
            date_from = date.fromisoformat(date_from) if date_from else None
            date_to = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            raise serializers.ValidationError("Invalid date format. Use YYYY-MM-DD.")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError("date_from cannot be later than date_to.")
        if date_from:
            bookings = bookings.filter(date__gte=date_from)
        if date_to:
            bookings = bookings.filter(date__lte=date_to)
        return bookings

    def _filter_completed_date_range(self, bookings):
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        try:
            date_from = date.fromisoformat(date_from) if date_from else None
            date_to = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            raise serializers.ValidationError("Invalid date format. Use YYYY-MM-DD.")
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError("date_from cannot be later than date_to.")
        if date_from:
            bookings = bookings.filter(
                Q(completed_on__gte=date_from)
                | Q(completed_on__isnull=True, date__gte=date_from)
            )
        if date_to:
            bookings = bookings.filter(
                Q(completed_on__lte=date_to)
                | Q(completed_on__isnull=True, date__lte=date_to)
            )
        return bookings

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
            booking.completed_on = timezone.localdate()
            booking.save(update_fields=["status", "completed_on", "updated_at"])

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
        scheduled_bookings = self._filter_date_range(Booking.objects.all())
        completed = self._filter_completed_date_range(
            Booking.objects.filter(status=Booking.Status.COMPLETED)
        )
        booking = scheduled_bookings | completed
        total_bookings = booking.count()
        completed_bookings = completed.count()
        canceled_bookings = booking.filter(status=Booking.Status.CANCELLED).count()
        pending_bookings = booking.filter(status=Booking.Status.PENDING).count()
        confirmed_bookings = booking.filter(status=Booking.Status.CONFIRMED).count()
        total_revenue = completed.aggregate(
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
        top_booking = self._filter_completed_date_range(Booking.objects.filter(
            status=Booking.Status.COMPLETED
        )).values(
            "service__name"
        ).annotate(
            booking_count=Count("id")
        ).order_by("-booking_count")[:5]

        return Response(top_booking)

    @action(detail=False, methods=["get"], permission_classes=[IsCosmetologist])
    def revenue(self, request):
        booking = self._filter_completed_date_range(
            Booking.objects.filter(status=Booking.Status.COMPLETED)
        )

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

    @action(detail=False, methods=["get"], permission_classes=[IsCosmetologist])
    def revenue_chart(self, request):
        bookings = self._filter_completed_date_range(
            Booking.objects.filter(status=Booking.Status.COMPLETED)
        )
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")
        try:
            start = date.fromisoformat(date_from) if date_from else None
            end = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            raise serializers.ValidationError("Invalid date format. Use YYYY-MM-DD.")

        totals_by_date = {}
        for completed_on, appointment_date, amount in bookings.values_list(
            "completed_on", "date", "total_price"
        ):
            bucket_date = completed_on or appointment_date
            totals_by_date[bucket_date] = totals_by_date.get(bucket_date, Decimal("0.00")) + amount

        monthly = bool(start and end and (end - start).days > 62)
        if monthly:
            values = {}
            for completed_date, total in totals_by_date.items():
                month = completed_date.replace(day=1)
                values[month] = values.get(month, Decimal("0.00")) + total
            cursor = start.replace(day=1)
            buckets = []
            while cursor <= end:
                buckets.append((cursor, values.get(cursor, Decimal("0.00"))))
                if cursor.month == 12:
                    cursor = cursor.replace(year=cursor.year + 1, month=1)
                else:
                    cursor = cursor.replace(month=cursor.month + 1)
            labels = [bucket.strftime("%b %Y") for bucket, _ in buckets]
        else:
            if start and end:
                buckets = []
                cursor = start
                while cursor <= end:
                    buckets.append((cursor, totals_by_date.get(cursor, Decimal("0.00"))))
                    cursor += timedelta(days=1)
            else:
                buckets = sorted(totals_by_date.items())
            labels = [
                f"{bucket.day} {bucket.strftime('%b')}" if hasattr(bucket, "strftime") else str(bucket)
                for bucket, _ in buckets
            ]

        return Response({"labels": labels, "values": [total or Decimal("0.00") for _, total in buckets]})
