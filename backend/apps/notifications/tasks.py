from celery import shared_task
from apps.notifications.models import Notification
from django.conf import settings
from django.utils import timezone
from datetime import timedelta, datetime
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.core.mail import send_mail
from apps.bookings.models import Booking
from apps.notifications.models import Notification
from apps.notifications.services import create_notification


@shared_task(
    bind=True,
    max_retries=4,
)
def send_notification(self, notification_id):
    notification = Notification.objects.filter(
        pk=notification_id
    ).first()

    if notification is None:
        return "Notification not found"

    if notification.status == Notification.Status.SENT:
        return "Already sent"

    if notification.status != Notification.Status.PENDING:
        return "Notification is not pending"

    notification.attempts += 1

    try:
        send_mail(
            subject="Zakolyuka — уведомление о записи",
            message=notification.message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[notification.recipient.email],
            fail_silently=False,
        )

    except Exception as error:
        notification.last_error = str(error)

        if self.request.retries >= self.max_retries:
            notification.status = Notification.Status.FAILED
            notification.save(update_fields=[
                "status",
                "attempts",
                "last_error",
            ])
            return "Maximum retries exceeded"

        notification.save(update_fields=[
            "attempts",
            "last_error",
        ])

        countdown = 30 * (2 ** self.request.retries)

        raise self.retry(
            exc=error,
            countdown=countdown,
        )

    notification.status = Notification.Status.SENT
    notification.sent_at = timezone.now()
    notification.last_error = ""

    notification.save(update_fields=[
        "status",
        "sent_at",
        "last_error",
        "attempts",
    ])

    return "Notification sent successfully"


@shared_task
def create_booking_reminders():
    now = timezone.localtime()
    target = now + timedelta(hours=24)

    start_datetime = target - timedelta(minutes=5)
    end_datetime = target + timedelta(minutes=5)

    bookings = Booking.objects.filter(
        status=Booking.Status.CONFIRMED,
    )

    if start_datetime.date() == end_datetime.date():
        bookings = bookings.filter(
            date=start_datetime.date(),
            start_time__gte=start_datetime.time(),
            start_time__lte=end_datetime.time(),
        )
    else:
        bookings = bookings.filter(
            Q(
                date=start_datetime.date(),
                start_time__gte=start_datetime.time(),
            )
            | Q(
                date=end_datetime.date(),
                start_time__lte=end_datetime.time(),
            )
        )

    reminders_created = 0

    for booking in bookings:
        try:
            with transaction.atomic():
                notification = create_notification(
                    recipient=booking.client,
                    booking=booking,
                    notification_type=Notification.NotificationType.BOOKING_REMINDER,
                    message=(
                        f"Напоминаем: завтра у вас запись на "
                        f"{booking.start_time.strftime('%H:%M')}.\n"
                        "Подтвердите визит или запросите перенос в личном кабинете Zakolyuka."
                    ),
                )

                transaction.on_commit(
                    lambda notification_id=notification.id: (
                        send_notification.delay(str(notification_id))
                    )
                )

                reminders_created += 1

        except IntegrityError:
            continue

    return f"Created {reminders_created} booking reminders"
