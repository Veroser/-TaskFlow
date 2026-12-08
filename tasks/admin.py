"""Регистрация моделей в административной панели."""

from django.contrib import admin

from .models import Project, Task


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "owner", "is_archived", "created_at")
    list_filter = ("is_archived", "created_at")
    search_fields = ("name", "owner__username")
    raw_id_fields = ("owner",)


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "project", "status", "priority", "due_date", "completed_at")
    list_filter = ("status", "priority", "project")
    search_fields = ("title", "description", "project__name")
    date_hierarchy = "created_at"
    raw_id_fields = ("project",)
