from django.contrib import admin

from .models import Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = (
        "name", "price_min", "price_max", "price_unit",
        "material_cost", "duration_minutes", "is_active", "updated_at",
    )
    list_filter = ("is_active",)
    search_fields = ("name", "description", "contraindications", "price_unit")
    list_editable = ("is_active",)
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)
    list_per_page = 50
