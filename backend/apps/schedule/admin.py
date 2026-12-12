from django.contrib import admin

from .models import Schedule, ScheduleException


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ("weekday", "start_time", "end_time", "is_active")
    list_filter = ("weekday", "is_active")
    ordering = ("weekday", "start_time")
    readonly_fields = ("created_at", "updated_at")


@admin.register(ScheduleException)
class ScheduleExceptionAdmin(admin.ModelAdmin):
    list_display = ("date", "is_day_off", "start_time", "end_time", "reason")
    list_filter = ("is_day_off",)
    search_fields = ("reason",)
    date_hierarchy = "date"
    ordering = ("-date",)
    readonly_fields = ("created_at", "updated_at")
