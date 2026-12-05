from django.contrib import admin

from .models import CanDo, QuizQuestion, TaskTemplate


class TaskInline(admin.TabularInline):
    model = TaskTemplate
    extra = 0


class QuizInline(admin.StackedInline):
    model = QuizQuestion
    extra = 0


@admin.register(CanDo)
class CanDoAdmin(admin.ModelAdmin):
    list_display = ("code", "level", "area", "description", "required")
    list_filter = ("level", "area", "required")
    search_fields = ("code", "description")
    inlines = [TaskInline, QuizInline]


@admin.register(TaskTemplate)
class TaskTemplateAdmin(admin.ModelAdmin):
    list_display = ("title", "can_do", "skill", "channel", "min_score")
    list_filter = ("channel", "skill", "can_do__level")


@admin.register(QuizQuestion)
class QuizQuestionAdmin(admin.ModelAdmin):
    list_display = ("can_do", "statement")
    list_filter = ("can_do__level",)
