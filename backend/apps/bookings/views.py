import csv
from rest_framework.viewsets import ModelViewSet
from .serializers import BookingSerializer, ExpenseSerializer, VisitNotesSerializer, WaitlistEntrySerializer
from apps.services.permissions import IsCosmetologist, IsClient
from rest_framework.permissions import IsAuthenticated
from .models import Booking, Expense, WaitlistEntry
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
from django.http import HttpResponse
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
            "resolve_reschedule",
            "visit_notes",
            "send_aftercare",
            "export_schedule",
        ]
        client_actions = ["client_confirm", "request_reschedule"]

        if self.action in cosmetologist_actions:
            return [IsCosmetologist()]

        if self.action in client_actions:
            return [IsClient()]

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

    def _filter_expense_date_range(self, expenses):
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
            expenses = expenses.filter(date__gte=date_from)
        if date_to:
            expenses = expenses.filter(date__lte=date_to)
        return expenses

    def _notify_waitlist(self, booking, service=None, opening_date=None):
        service = service or booking.service
        opening_date = opening_date or booking.date
        entries = WaitlistEntry.objects.filter(
            service=service,
            date=opening_date,
            notified_at__isnull=True,
        ).exclude(client=booking.client).select_related("client")
        for entry in entries:
            notification = create_notification(
                recipient=entry.client,
                booking=booking,
                notification_type=Notification.NotificationType.WAITLIST_OPENING,
                message=(
                    f"Освободилось время на услугу «{service.name}» "
                    f"{opening_date:%d.%m.%Y}. Проверьте свободные слоты и запишитесь."
                ),
            )
            entry.notified_at = timezone.now()
            entry.save(update_fields=["notified_at"])
            transaction.on_commit(
                lambda notification_id=notification.id: send_notification.delay(str(notification_id))
            )

    def perform_update(self, serializer):
        booking = serializer.instance
        old_service = booking.service
        old_date = booking.date
        old_start_time = booking.start_time
        with transaction.atomic():
            updated = serializer.save()
            if (
                old_service.pk != updated.service_id
                or old_date != updated.date
                or old_start_time != updated.start_time
            ):
                self._notify_waitlist(
                    updated,
                    service=old_service,
                    opening_date=old_date,
                )
                notification = create_notification(
                    recipient=updated.client,
                    booking=updated,
                    notification_type=Notification.NotificationType.BOOKING_RESCHEDULED,
                    message=(
                        f"Ваша запись «{updated.service.name}» перенесена на "
                        f"{updated.date:%d.%m.%Y} в {updated.start_time:%H:%M}."
                    ),
                )
                transaction.on_commit(
                    lambda: send_notification.delay(str(notification.id))
                )

    def perform_create(self, serializer):
        with transaction.atomic():
            booking = serializer.save(client=self.request.user)
            WaitlistEntry.objects.filter(
                client=self.request.user,
                service=booking.service,
                date=booking.date,
            ).delete()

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
            self._notify_waitlist(booking)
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

    @action(detail=True, methods=["post"], permission_classes=[IsClient])
    def client_confirm(self, request, pk=None):
        booking = get_object_or_404(self.get_queryset(), pk=pk)
        if booking.status != Booking.Status.CONFIRMED:
            raise serializers.ValidationError("Only confirmed appointments can be confirmed by a client.")
        booking.client_confirmed = True
        booking.save(update_fields=["client_confirmed", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[IsClient])
    def request_reschedule(self, request, pk=None):
        booking = get_object_or_404(self.get_queryset(), pk=pk)
        if booking.status not in [Booking.Status.PENDING, Booking.Status.CONFIRMED] or booking.date < timezone.localdate():
            raise serializers.ValidationError("This appointment cannot be rescheduled.")
        if booking.reschedule_requested:
            raise serializers.ValidationError("A reschedule request is already pending.")
        booking.reschedule_requested = True
        booking.save(update_fields=["reschedule_requested", "updated_at"])
        cosmetologist = Client.objects.filter(role=Client.Role.COSMETOLOGIST).first()
        if cosmetologist:
            notification = create_notification(
                recipient=cosmetologist,
                booking=booking,
                notification_type=Notification.NotificationType.RESCHEDULE_REQUESTED,
                message=f"{booking.client.get_full_name() or booking.client.username} просит перенести запись «{booking.service.name}» на {booking.date:%d.%m.%Y} в {booking.start_time:%H:%M}.",
            )
            transaction.on_commit(lambda: send_notification.delay(str(notification.id)))
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["post"], permission_classes=[IsCosmetologist])
    def resolve_reschedule(self, request, pk=None):
        booking = get_object_or_404(self.get_queryset(), pk=pk)
        if not booking.reschedule_requested:
            raise serializers.ValidationError("There is no pending reschedule request.")
        booking.reschedule_requested = False
        booking.save(update_fields=["reschedule_requested", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=["patch"], permission_classes=[IsCosmetologist])
    def visit_notes(self, request, pk=None):
        booking = get_object_or_404(self.get_queryset(), pk=pk)
        if booking.status != Booking.Status.COMPLETED:
            raise serializers.ValidationError("Visit notes can be saved after the appointment is completed.")
        notes_serializer = VisitNotesSerializer(
            booking, data=request.data, partial=True,
        )
        notes_serializer.is_valid(raise_exception=True)
        notes_serializer.save()
        return Response(BookingSerializer(booking, context={"request": request}).data)

    @action(detail=True, methods=["post"], permission_classes=[IsCosmetologist])
    def send_aftercare(self, request, pk=None):
        with transaction.atomic():
            booking = get_object_or_404(
                self.get_queryset().select_for_update(), pk=pk
            )
            if booking.status != Booking.Status.COMPLETED:
                raise serializers.ValidationError(
                    "Aftercare instructions can only be sent after a completed visit."
                )
            instructions = request.data.get(
                "aftercare_instructions", booking.aftercare_instructions
            )
            if not isinstance(instructions, str) or not instructions.strip():
                raise serializers.ValidationError({
                    "aftercare_instructions": "Enter aftercare instructions before sending."
                })
            if len(instructions) > 4000:
                raise serializers.ValidationError({
                    "aftercare_instructions": "Text must be at most 4000 characters."
                })
            booking.aftercare_instructions = instructions.strip()
            booking.save(update_fields=["aftercare_instructions", "updated_at"])
            notification = create_notification(
                recipient=booking.client,
                booking=booking,
                notification_type=Notification.NotificationType.AFTERCARE,
                message=(
                    f"Рекомендации после процедуры «{booking.service.name}»:\n\n"
                    f"{booking.aftercare_instructions}"
                ),
            )
            transaction.on_commit(
                lambda: send_notification.delay(str(notification.id))
            )
        return Response(status=status.HTTP_202_ACCEPTED)

    @action(detail=False, methods=["get"], permission_classes=[IsCosmetologist])
    def export_schedule(self, request):
        bookings = self._filter_date_range(
            self.get_queryset().select_related("client", "service")
        ).exclude(status=Booking.Status.CANCELLED).order_by("date", "start_time")
        response = HttpResponse(
            content_type="text/csv; charset=utf-8",
        )
        response.write("\ufeff")
        response["Content-Disposition"] = (
            'attachment; filename="zakolyuka-schedule.csv"'
        )
        writer = csv.writer(response)
        writer.writerow([
            "Дата", "Начало", "Окончание", "Услуга", "Клиент",
            "Контакт", "Статус",
        ])
        status_labels = {
            Booking.Status.PENDING: "Ожидает подтверждения",
            Booking.Status.CONFIRMED: "Подтверждена",
            Booking.Status.COMPLETED: "Завершена",
        }
        contact_labels = {
            Booking.ContactMethod.INSTAGRAM: "Instagram",
            Booking.ContactMethod.TELEGRAM: "Telegram",
        }

        def safe_spreadsheet_value(value):
            value = str(value)
            if value.lstrip(" \t\r\n").startswith(("=", "+", "-", "@")):
                return f"'{value}"
            return value

        for booking in bookings:
            contact = booking.contact_value
            if booking.contact_method and contact:
                contact = f"{contact_labels[booking.contact_method]}: {contact}"
            writer.writerow([
                booking.date.isoformat(),
                booking.start_time.strftime("%H:%M"),
                booking.end_time.strftime("%H:%M"),
                safe_spreadsheet_value(booking.service.name),
                safe_spreadsheet_value(
                    booking.client.get_full_name() or booking.client.username
                ),
                safe_spreadsheet_value(contact),
                status_labels[booking.status],
            ])
        return response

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
        procedure_costs = completed.aggregate(
            total=Sum("material_cost")
        )["total"] or Decimal("0.00")
        expenses = self._filter_expense_date_range(Expense.objects.all())
        total_expenses = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

        return Response({
            "total_bookings": total_bookings,
            "total_clients": booking.values("client_id").distinct().count(),
            "completed_bookings": completed_bookings,
            "canceled_bookings": canceled_bookings,
            "pending_bookings": pending_bookings,
            "confirmed_bookings": confirmed_bookings,
            "total_revenue": total_revenue,
            "total_expenses": total_expenses,
            "procedure_costs": procedure_costs,
            "net_profit": total_revenue - total_expenses - procedure_costs,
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
        expenses = self._filter_expense_date_range(Expense.objects.all())
        total_expenses = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        procedure_costs = booking.aggregate(
            total=Sum("material_cost")
        )["total"] or Decimal("0.00")

        return Response({
            "total_revenue": total_revenue,
            "average_check": average_check,
            "completed_bookings": completed_bookings,
            "total_expenses": total_expenses,
            "procedure_costs": procedure_costs,
            "net_profit": total_revenue - total_expenses - procedure_costs,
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


class ExpenseViewSet(ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [IsCosmetologist]
    queryset = Expense.objects.all()
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        date_from = self.request.query_params.get("date_from")
        date_to = self.request.query_params.get("date_to")
        expenses = Expense.objects.all()
        try:
            date_from = date.fromisoformat(date_from) if date_from else None
            date_to = date.fromisoformat(date_to) if date_to else None
        except ValueError:
            raise serializers.ValidationError("Invalid date format. Use YYYY-MM-DD.")
        if date_from:
            expenses = expenses.filter(date__gte=date_from)
        if date_to:
            expenses = expenses.filter(date__lte=date_to)
        return expenses


class WaitlistEntryViewSet(ModelViewSet):
    serializer_class = WaitlistEntrySerializer
    permission_classes = [IsClient]
    http_method_names = ["get", "post", "delete", "head", "options"]

    def get_queryset(self):
        return WaitlistEntry.objects.filter(client=self.request.user).select_related("service")

    def perform_create(self, serializer):
        serializer.save(client=self.request.user)
