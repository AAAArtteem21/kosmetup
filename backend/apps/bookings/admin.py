from django.contrib import admin

from .models import Booking, Expense, WaitlistEntry


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = (
        "date",
        "start_time",
        "client",
        "service",
        "status",
        "total_price",
        "reschedule_requested",
        "client_confirmed",
    )
    list_filter = ("status", "reschedule_requested", "client_confirmed", "service")
    search_fields = (
        "client__username",
        "client__first_name",
        "client__last_name",
        "client__email",
        "service__name",
        "contact_value",
    )
    list_select_related = ("client", "service")
    autocomplete_fields = ("client", "service")
    date_hierarchy = "date"
    ordering = ("-date", "-start_time")
    readonly_fields = tuple(field.name for field in Booking._meta.fields)
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("date", "category", "description", "amount")
    list_filter = ("category", "date")
    search_fields = ("description",)
    date_hierarchy = "date"
    ordering = ("-date",)
    list_per_page = 50


@admin.register(WaitlistEntry)
class WaitlistEntryAdmin(admin.ModelAdmin):
    list_display = ("client", "service", "date", "notified_at", "created_at")
    list_filter = ("date", "service")
    search_fields = (
        "client__username",
        "client__first_name",
        "client__last_name",
        "client__email",
        "service__name",
    )
    list_select_related = ("client", "service")
    autocomplete_fields = ("client", "service")
    date_hierarchy = "date"
    readonly_fields = tuple(field.name for field in WaitlistEntry._meta.fields)
    list_per_page = 50

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
