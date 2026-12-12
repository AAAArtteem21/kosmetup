from django.contrib import admin

from .models import GiftCertificateOrder


@admin.register(GiftCertificateOrder)
class GiftCertificateOrderAdmin(admin.ModelAdmin):
    list_display = (
        "created_at",
        "buyer",
        "recipient_name",
        "amount",
        "status",
        "code",
    )
    list_filter = ("status", "created_at")
    search_fields = (
        "buyer__username",
        "buyer__email",
        "recipient_name",
        "recipient_email",
        "code",
    )
    list_select_related = ("buyer",)
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    readonly_fields = tuple(field.name for field in GiftCertificateOrder._meta.fields)
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
