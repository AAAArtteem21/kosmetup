from django.contrib import admin

from .models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "recipient",
        "notification_type",
        "status",
        "is_read",
        "attempts",
    )
    list_filter = ("status", "notification_type", "is_read")
    search_fields = (
        "recipient__username",
        "recipient__email",
        "recipient__first_name",
        "recipient__last_name",
        "booking__client__username",
    )
    list_select_related = ("recipient", "booking", "booking__client")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    readonly_fields = tuple(field.name for field in Notification._meta.fields)
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
