from django.contrib import admin

from .models import PortfolioWork


@admin.register(PortfolioWork)
class PortfolioWorkAdmin(admin.ModelAdmin):
    list_display = ("title", "media_type", "views_count", "likes_count", "created_at")
    search_fields = ("title", "caption")
    date_hierarchy = "created_at"
    ordering = ("-created_at",)
    readonly_fields = ("views_count", "likes_count", "liked_by", "created_at")
    list_per_page = 50
    actions = None

    @admin.display(description="Likes")
    def likes_count(self, obj):
        return obj.likes_count

    def delete_model(self, request, obj):
        stored_files = [stored for stored in (obj.image, obj.video) if stored]
        super().delete_model(request, obj)
        for stored in stored_files:
            stored.delete(save=False)
