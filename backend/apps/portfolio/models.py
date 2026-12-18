import uuid

from django.conf import settings
from django.db import models


class PortfolioWork(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    image = models.FileField(upload_to="portfolio/%Y/%m/", blank=True)
    video = models.FileField(upload_to="portfolio/videos/%Y/%m/", blank=True)
    title = models.CharField(max_length=120)
    caption = models.TextField(blank=True, max_length=1200)
    views_count = models.PositiveIntegerField(default=0)
    liked_by = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        blank=True,
        related_name="liked_portfolio_works",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    @property
    def media_type(self):
        return "video" if self.video else "image"

    @property
    def likes_count(self):
        return self.liked_by.count()

