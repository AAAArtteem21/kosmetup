from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Client, StudioProfile


@admin.register(Client)
class ClientAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Profile", {"fields": ("role", "created_at")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        (None, {"fields": ("email",)}),
    )
    readonly_fields = ("role", "created_at")
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "role",
        "is_staff",
        "is_active",
        "created_at",
    )
    list_filter = ("role", "is_staff", "is_active", "is_superuser", "groups")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-created_at",)
    list_per_page = 50
    actions = ("grant_cosmetologist_role",)

    @admin.action(description="Grant cosmetologist role to selected users")
    def grant_cosmetologist_role(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, "Only a superuser can assign this role.", level="error")
            return

        if queryset.count() != 1:
            self.message_user(request, "Select exactly one user for the cosmetologist account.", level="error")
            return

        selected_user = queryset.first()
        if Client.objects.filter(role=Client.Role.COSMETOLOGIST).exclude(pk=selected_user.pk).exists():
            self.message_user(request, "Only one cosmetologist account is allowed.", level="error")
            return

        queryset.update(role=Client.Role.COSMETOLOGIST)
        self.message_user(request, "Cosmetologist role assigned to the selected user.")

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            actions.pop("grant_cosmetologist_role", None)
        return actions


admin.site.register(StudioProfile)
admin.site.site_header = "Zakolyuka — администрирование"
admin.site.site_title = "Zakolyuka"
admin.site.index_title = "Studio management"
