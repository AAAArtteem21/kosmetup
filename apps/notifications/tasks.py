from celery import shared_task
from apps.notifications.models import Notification
from django.conf import settings
from django.utils import timezone

from django.core.mail import send_mail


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
            subject="Kosmetup — уведомление о записи",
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
