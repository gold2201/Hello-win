"""Админка заданий; одобрение/отклонение идёт через общий сервис (атомарно)."""

from django.contrib import admin, messages

from .models import Task, TaskRequest
from .services import process_task_request


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "created_by", "reward", "is_active", "created_at")
    list_select_related = ("user", "created_by")
    list_filter = ("is_active",)
    search_fields = ("title", "description", "user__username")
    list_editable = ("reward", "is_active")
    readonly_fields = ("created_at", "updated_at")


@admin.register(TaskRequest)
class TaskRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "task", "status", "processed_by", "created_at", "processed_at")
    list_select_related = ("user", "task", "processed_by")
    list_filter = ("status", "created_at")
    search_fields = ("user__username", "task__title")
    readonly_fields = (
        "user",
        "task",
        "status",
        "processed_by",
        "processed_at",
        "created_at",
        "updated_at",
    )
    ordering = ("-created_at",)
    actions = ["approve_requests", "reject_requests"]

    def _process(self, request, queryset, action):
        done = 0
        for pk in queryset.filter(status="pending").values_list("pk", flat=True):
            try:
                process_task_request(pk, request.user, action)
                done += 1
            except ValueError:
                continue
        self.message_user(request, f"Обработано запросов: {done}", messages.SUCCESS)

    @admin.action(description="Одобрить выбранные запросы")
    def approve_requests(self, request, queryset):
        self._process(request, queryset, "approve")

    @admin.action(description="Отклонить выбранные запросы")
    def reject_requests(self, request, queryset):
        self._process(request, queryset, "reject")
