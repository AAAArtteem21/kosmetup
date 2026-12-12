from django.contrib import admin

from .models import PortfolioWork


@admin.register(PortfolioWork)
class PortfolioWorkAdmin(admin.ModelAdmin):
    list_display = ("title", "views_count", "likes_count", "created_at")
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
        stored_image = obj.image
        super().delete_model(request, obj)
        if stored_image:
            stored_image.delete(save=False)
