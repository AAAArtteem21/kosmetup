from django.db import models
import uuid
from apps.users.models import Client
from apps.bookings.models import Booking
from django.db.models import Q

class Notification(models.Model):
    class NotificationType(models.TextChoices):
        BOOKING_CREATED = "booking_created", "Booking created"
        NEW_BOOKING_FOR_STAFF = "new_booking_staff", "New booking for staff"
        BOOKING_CONFIRMED = "booking_confirmed", "Booking confirmed"
        BOOKING_CANCELLED = "booking_cancelled", "Booking cancelled"
        BOOKING_RESCHEDULED = "booking_rescheduled", "Booking rescheduled"
        BOOKING_REMINDER = "booking_reminder", "Booking reminder"
        RESCHEDULE_REQUESTED = "reschedule_requested", "Reschedule requested"
        WAITLIST_OPENING = "waitlist_opening", "Waitlist opening"
        AFTERCARE = "aftercare", "Aftercare instructions"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )
    recipient = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="notifications")
    booking = models.ForeignKey(Booking, on_delete=models.PROTECT, related_name="notifications")
    notification_type = models.CharField(max_length=20, choices=NotificationType.choices)
    message = models.TextField()
    last_error = models.TextField(blank=True)
    is_read = models.BooleanField(default=False)
    attempts = models.PositiveIntegerField(default=0)
    next_retry_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True, default=None)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            models.UniqueConstraint(
                fields=["booking", "notification_type"],
                condition=Q(
                    notification_type="booking_reminder"
                ),
                name="unique_booking_reminder",
            ),
        ]

