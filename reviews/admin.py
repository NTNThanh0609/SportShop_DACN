from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "user", "rating", "is_visible", "created_at")
    list_filter = ("rating", "is_visible", "created_at")
    search_fields = ("product__name", "user__username", "comment")
    list_select_related = ("product", "user")
    list_editable = ("is_visible",)
    readonly_fields = ("created_at", "updated_at")
