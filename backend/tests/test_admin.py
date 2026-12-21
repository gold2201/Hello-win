"""Админка: массовые действия над заявками идут через сервис."""

import pytest
from django.urls import reverse

from apps.tasks.models import TaskRequest
from apps.tasks.services import submit_task_request
from apps.users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture
def admin_client(client):
    admin = User.objects.create_superuser(username="root", password="pass12345!")
    client.force_login(admin)
    return client


def _run(client, action, ids):
    return client.post(
        reverse("admin:tasks_taskrequest_changelist"),
        {"action": action, "_selected_action": [str(i) for i in ids]},
        follow=True,
    )


def test_admin_approve_credits_once(admin_client, user, task):
    req = submit_task_request(user, task.id)
    assert _run(admin_client, "approve_requests", [req.id]).status_code == 200
    _run(admin_client, "approve_requests", [req.id])  # повтор не начисляет
    user.profile.refresh_from_db()
    assert user.profile.balance == 150
    assert TaskRequest.objects.get(pk=req.pk).status == "approved"


def test_admin_reject(admin_client, user, task):
    req = submit_task_request(user, task.id)
    _run(admin_client, "reject_requests", [req.id])
    user.profile.refresh_from_db()
    assert user.profile.balance == 100
    assert TaskRequest.objects.get(pk=req.pk).status == "rejected"


@pytest.mark.parametrize(
    "name", ["users_user", "users_playerprofile", "gifts_gift", "slot_slotspin", "tasks_task"]
)
def test_changelists_open(admin_client, name):
    assert admin_client.get(reverse(f"admin:{name}_changelist")).status_code == 200
