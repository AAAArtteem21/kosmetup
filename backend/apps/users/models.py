from django.db import models
import uuid
from django.contrib.auth.models import AbstractUser

class Client(AbstractUser):
    class Role(models.TextChoices):
        CLIENT = "client", "Client"
        COSMETOLOGIST = "cosmetologist", "Cosmetologist"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=254, unique=True)
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CLIENT, editable=False)
    care_notes = models.TextField(blank=True, max_length=2000)
    telegram_chat_id = models.CharField(max_length=64, blank=True, default="")
    email_verified_at = models.DateTimeField(null=True, blank=True)
    consent_accepted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["role"],
                condition=models.Q(role="cosmetologist"),
                name="unique_cosmetologist_account",
            ),
        ]

    def __str__(self):
        return self.username


class StudioProfile(models.Model):
    """Public landing content editable by the cosmetologist in the profile."""

    SINGLETON_PK = 1

    id = models.PositiveSmallIntegerField(primary_key=True, default=SINGLETON_PK, editable=False)
    name = models.CharField(max_length=120, blank=True, default="")
    address = models.CharField(max_length=255, blank=True, default="")
    phone = models.CharField(max_length=64, blank=True, default="")
    email = models.EmailField(max_length=254, blank=True, default="")
    instagram = models.CharField(max_length=255, blank=True, default="")
    telegram = models.CharField(max_length=255, blank=True, default="")
    working_hours = models.CharField(max_length=255, blank=True, default="")
    map_url = models.CharField(max_length=500, blank=True, default="")
    hero_title = models.CharField(max_length=160, blank=True, default="")
    hero_subtitle = models.TextField(blank=True, default="")
    services_title = models.CharField(max_length=160, blank=True, default="")
    services_empty_text = models.CharField(max_length=255, blank=True, default="")
    works_title = models.CharField(max_length=160, blank=True, default="")
    works_lead = models.CharField(max_length=300, blank=True, default="")
    payment_note = models.TextField(blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Studio landing profile"
        verbose_name_plural = "Studio landing profile"

    def save(self, *args, **kwargs):
        self.pk = self.SINGLETON_PK
        super().save(*args, **kwargs)

    def __str__(self):
        return "Studio landing profile"
