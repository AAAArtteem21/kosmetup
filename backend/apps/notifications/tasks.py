from celery import shared_task
from apps.notifications.models import Notification
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from django.db import transaction, IntegrityError
from django.db.models import Q
from django.core.mail import send_mail
from apps.bookings.models import Booking
from apps.notifications.services import create_notification
import json
import logging
import urllib.request

logger = logging.getLogger(__name__)


def send_telegram_message(chat_id, text):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = json.dumps({"chat_id": chat_id, "text": text}).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=10) as response:  # noqa: S310
        return response.read()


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

        if settings.TELEGRAM_BOT_TOKEN and notification.recipient.telegram_chat_id:
            try:
                send_telegram_message(
                    notification.recipient.telegram_chat_id,
                    notification.message,
                )
            except Exception as telegram_error:  # pragma: no cover - depends on Telegram
                logger.warning(
                    "Could not send Telegram notification %s: %s",
                    notification.id,
                    telegram_error,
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
            logger.error(
                "Notification %s failed after %s attempts: %s",
                notification.id,
                notification.attempts,
                error,
            )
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
