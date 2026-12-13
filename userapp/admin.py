from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("full_name", "user", "phone", "status", "created_at")
    list_filter = ("status", "created_at")
    search_fields = ("full_name", "user__email", "phone")
    readonly_fields = ("created_at", "updated_at")
