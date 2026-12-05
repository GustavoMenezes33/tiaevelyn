from django.contrib import admin

from .models import StudentProfile, TelegramLinkCode


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "level", "level_source", "telegram_user_id", "updated_at")
    list_filter = ("level", "level_source")
    search_fields = ("user__username", "user__first_name", "user__last_name", "telegram_user_id")


@admin.register(TelegramLinkCode)
class TelegramLinkCodeAdmin(admin.ModelAdmin):
    list_display = ("student", "code", "created_at", "used_at")
