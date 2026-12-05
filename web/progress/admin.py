from django.contrib import admin

from .models import ActivityAttempt, CanDoStatus, LevelChange, VocabularyItem


@admin.register(ActivityAttempt)
class ActivityAttemptAdmin(admin.ModelAdmin):
    list_display = ("student", "skill", "can_do", "channel", "score", "is_level_test", "created_at")
    list_filter = ("channel", "skill", "is_level_test")
    search_fields = ("student__user__username", "summary")


@admin.register(CanDoStatus)
class CanDoStatusAdmin(admin.ModelAdmin):
    list_display = ("student", "can_do", "status", "evidences", "best_score")
    list_filter = ("status", "can_do__level")


@admin.register(LevelChange)
class LevelChangeAdmin(admin.ModelAdmin):
    list_display = ("student", "from_level", "to_level", "reason", "changed_by", "created_at")


@admin.register(VocabularyItem)
class VocabularyItemAdmin(admin.ModelAdmin):
    list_display = ("student", "term", "meaning", "repetitions", "interval_days", "due_at")
    search_fields = ("term", "meaning")
