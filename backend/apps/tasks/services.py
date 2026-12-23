"""Заявки на задания: создание (с уведомлением админов по WebSocket) и обработка."""

import logging

from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.users.services import credit_user, lock_profile

from .models import Task, TaskRequest
from .serializers import TaskRequestReadSerializer

logger = logging.getLogger(__name__)
ADMIN_GROUP = "admin_notifications"


def available_tasks(user):
    """Задания, доступные игроку: назначенные ему и общие (без владельца), только активные."""
    return Task.objects.filter(Q(user=user) | Q(user__isnull=True), is_active=True)


def _notify_admins(task_request_id) -> None:
    """Отправка в WebSocket после коммита; сбой канала не ломает основной запрос."""
    try:
        task_request = TaskRequest.objects.select_related("user", "task").get(pk=task_request_id)
        async_to_sync(get_channel_layer().group_send)(
            ADMIN_GROUP,
            {"type": "new_task_request", "data": TaskRequestReadSerializer(task_request).data},
        )
    except Exception:
        logger.exception("Не удалось отправить уведомление админам")


@transaction.atomic
def submit_task_request(user, task_id) -> TaskRequest:
    """Создаёт заявку; повторная заявка на то же задание, пока есть pending, запрещена."""
    task = available_tasks(user).get(pk=task_id)  # чужие и скрытые задания -> DoesNotExist
    lock_profile(user)  # сериализует параллельные заявки одного пользователя
    if TaskRequest.objects.filter(user=user, task=task, status="pending").exists():
        raise ValueError("Заявка на это задание уже отправлена")
    task_request = TaskRequest.objects.create(user=user, task=task)
    if task.created_by_id is None:  # заявки на задания админов подарков видны им в панели
        transaction.on_commit(lambda: _notify_admins(task_request.pk))
    return task_request


@transaction.atomic
def process_task_request(request_id, admin, action: str) -> TaskRequest:
    """Одобряет/отклоняет заявку; при одобрении начисляет награду. Бросает ValueError."""
    task_request = TaskRequest.objects.select_for_update().select_related("task").get(pk=request_id)
    if task_request.status != "pending":
        raise ValueError("Запрос уже обработан")
    if action not in ("approve", "reject"):
        raise ValueError("Неверное действие")

    task_request.status = "approved" if action == "approve" else "rejected"
    task_request.processed_by = admin
    task_request.processed_at = timezone.now()
    task_request.save(update_fields=["status", "processed_by", "processed_at", "updated_at"])
    if action == "approve":
        credit_user(task_request.user, task_request.task.reward)
    return task_request
