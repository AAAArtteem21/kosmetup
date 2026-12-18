from django.db import models
import uuid
from apps.users.models import Client
from apps.services.models import Service

class Booking(models.Model):
    class ContactMethod(models.TextChoices):
        INSTAGRAM = "instagram", "Instagram"
        TELEGRAM = "telegram", "Telegram"

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        CONFIRMED = "confirmed", "Confirmed"
        COMPLETED = "completed", "Completed"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(
        primary_key=True,
        default=uuid.uuid4,
        editable=False
    )
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name="bookings")
    service = models.ForeignKey(Service, on_delete=models.PROTECT, related_name="bookings")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.PENDING)
    completed_on = models.DateField(null=True, blank=True)
    client_confirmed = models.BooleanField(default=False)
    reschedule_requested = models.BooleanField(default=False)
    cosmetologist_notes = models.TextField(blank=True, max_length=4000)
    aftercare_instructions = models.TextField(blank=True, max_length=4000)
    next_visit_date = models.DateField(null=True, blank=True)
    material_cost = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    certificate = models.ForeignKey(
        "gift_certificates.GiftCertificateOrder",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="applied_bookings",
    )
    certificate_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=12, decimal_places=2)
    price_max = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_unit = models.CharField(max_length=50, default="за процедуру")
    amount_received = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    amount_spent = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    contact_method = models.CharField(
        max_length=12,
        choices=ContactMethod.choices,
        blank=True,
        default="",
    )
    contact_value = models.CharField(max_length=100, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(total_price__gte=0),
                name="total_price_cannot_be_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(material_cost__gte=0),
                name="booking_material_cost_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(certificate_amount__gte=0),
                name="booking_certificate_amount_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(certificate_amount__lte=models.F("total_price")),
                name="booking_certificate_amount_lte_total",
            ),
            models.CheckConstraint(
                condition=models.Q(amount_received__isnull=True) | models.Q(amount_received__gte=0),
                name="booking_amount_received_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(amount_spent__isnull=True) | models.Q(amount_spent__gte=0),
                name="booking_amount_spent_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(end_time__gt=models.F("start_time")),
                name="booking_end_after_start",
            )
        ]

    @property
    def received_total(self):
        return self.amount_received if self.amount_received is not None else self.total_price

    @property
    def spent_total(self):
        return self.amount_spent if self.amount_spent is not None else self.material_cost

    @property
    def visit_profit(self):
        return self.received_total - self.spent_total


class WaitlistEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name="waitlist_entries")
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="waitlist_entries")
    date = models.DateField()
    notified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        constraints = [
            models.UniqueConstraint(fields=["client", "service", "date"], name="unique_client_service_waitlist_date"),
        ]


class Expense(models.Model):
    class Category(models.TextChoices):
        MATERIALS = "materials", "Материалы"
        RENT = "rent", "Аренда"
        EQUIPMENT = "equipment", "Оборудование"
        OTHER = "other", "Другое"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    category = models.CharField(max_length=20, choices=Category.choices, default=Category.OTHER)
    description = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="expense_amount_must_be_positive"),
        ]
