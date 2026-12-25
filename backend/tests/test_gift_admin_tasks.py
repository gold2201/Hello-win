"""Задания от админа подарков: создание, видимость, заявки и начисление наград."""

import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from django.conf import settings
from django.urls import reverse
from rest_framework.test import APIClient

from apps.gift_admin.models import GiftAdminLink
from apps.tasks.models import Task, TaskRequest
from apps.tasks.services import submit_task_request
from apps.users.models import User

pytestmark = pytest.mark.django_db


def _payload(**overrides):
    base = {"title": "Помыть посуду", "description": "Вся гора", "reward": settings.MIN_TASK_REWARD}
    return {**base, **overrides}


def _link(admin_api, player):
    admin_api.post(reverse("gift_admin_players"), {"link_key": player.link_key}, format="json")
    return reverse("gift_admin_player_tasks", args=[player.id])


def _new_task(admin_api, player, **overrides):
    resp = admin_api.post(_link(admin_api, player), _payload(**overrides), format="json")
    assert resp.status_code == 201, resp.data
    return resp.data


def _request(api, task_id):
    return api.post(reverse("task_request_create"), {"task_id": str(task_id)}, format="json")


@pytest.fixture
def player2(db):
    return User.objects.create_user(username="player2", password="pass12345!")


def _api(user):
    client = APIClient()
    client.force_authenticate(user)
    return client


def test_create_task_visible_only_to_its_player(gift_admin_api, gift_admin, api, user, player2):
    created = _new_task(gift_admin_api, user)
    assert Task.objects.get(pk=created["id"]).created_by == gift_admin
    assert [t["title"] for t in api.get(reverse("task_list")).data] == ["Помыть посуду"]
    assert _api(player2).get(reverse("task_list")).data == []


def test_global_tasks_still_visible_to_everyone(api, player2, task):
    assert [t["id"] for t in api.get(reverse("task_list")).data] == [str(task.id)]
    assert len(_api(player2).get(reverse("task_list")).data) == 1


def test_task_validation_and_unlinked_player(gift_admin_api, user):
    url = reverse("gift_admin_player_tasks", args=[user.id])
    assert gift_admin_api.post(url, _payload(), format="json").status_code == 404
    _link(gift_admin_api, user)
    below = _payload(reward=settings.MIN_TASK_REWARD - 1)
    assert gift_admin_api.post(url, below, format="json").status_code == 400
    no_reward = _payload()
    del no_reward["reward"]
    assert gift_admin_api.post(url, no_reward, format="json").status_code == 400
    boundary = _payload(reward=settings.MIN_TASK_REWARD)
    assert gift_admin_api.post(url, boundary, format="json").status_code == 201


def test_player_cannot_request_foreign_or_hidden_task(gift_admin_api, api, user, player2):
    mine = _new_task(gift_admin_api, user)
    assert _request(_api(player2), mine["id"]).status_code == 404  # чужое задание
    url = reverse("gift_admin_task", args=[mine["id"]])
    gift_admin_api.patch(url, {"is_active": False}, format="json")
    assert _request(api, mine["id"]).status_code == 404  # скрытое задание
    assert api.get(reverse("task_list")).data == []
    assert _request(api, uuid.uuid4()).status_code == 404


def test_approve_credits_once_and_reject_does_not(gift_admin_api, api, user):
    first = _new_task(gift_admin_api, user, reward=60)
    second = _new_task(gift_admin_api, user, title="Другое", reward=40)
    req1 = _request(api, first["id"]).data["id"]
    req2 = _request(api, second["id"]).data["id"]
    pending = gift_admin_api.get(reverse("gift_admin_task_requests"), {"status": "pending"}).data
    assert {r["id"] for r in pending} == {req1, req2} and pending[0]["player"] == "player"

    approve = reverse("gift_admin_task_request_process", args=[req1])
    assert gift_admin_api.post(approve, {"action": "approve"}, format="json").status_code == 200
    assert gift_admin_api.post(approve, {"action": "approve"}, format="json").status_code == 400
    reject = reverse("gift_admin_task_request_process", args=[req2])
    assert (
        gift_admin_api.post(reject, {"action": "reject"}, format="json").data["status"]
        == "rejected"
    )
    assert gift_admin_api.post(reject, {"action": "explode"}, format="json").status_code == 400
    user.profile.refresh_from_db()
    assert user.profile.balance == 100 + 60
    assert gift_admin_api.get(reverse("gift_admin_task_requests"), {"status": "pending"}).data == []


def test_other_admin_and_unlinked_admin_cannot_process(gift_admin_api, gift_admin, api, user):
    task = _new_task(gift_admin_api, user)
    req = _request(api, task["id"]).data["id"]
    url = reverse("gift_admin_task_request_process", args=[req])
    other = User.objects.create_user(username="other", password="pass12345!", role="gift_admin")
    other_api = _api(other)
    GiftAdminLink.objects.create(admin=other, player=user)
    assert other_api.get(reverse("gift_admin_task_requests")).data == []
    assert other_api.post(url, {"action": "approve"}, format="json").status_code == 404

    GiftAdminLink.objects.filter(admin=gift_admin).delete()  # игрок отвязал админа
    assert gift_admin_api.post(url, {"action": "approve"}, format="json").status_code == 404
    assert TaskRequest.objects.get(pk=req).status == "pending"


def test_task_patch_and_delete_rules(gift_admin_api, api, user):
    first = _new_task(gift_admin_api, user)
    used = _new_task(gift_admin_api, user, title="Используемое")
    _request(api, used["id"])
    patch = gift_admin_api.patch(
        reverse("gift_admin_task", args=[first["id"]]), {"reward": 80}, format="json"
    )
    assert patch.status_code == 200 and patch.data["reward"] == 80
    low = {"reward": settings.MIN_TASK_REWARD - 1}
    assert (
        gift_admin_api.patch(
            reverse("gift_admin_task", args=[first["id"]]), low, format="json"
        ).status_code
        == 400
    )
    assert gift_admin_api.delete(reverse("gift_admin_task", args=[first["id"]])).status_code == 204
    assert gift_admin_api.delete(reverse("gift_admin_task", args=[used["id"]])).status_code == 400
    assert gift_admin_api.delete(reverse("gift_admin_task", args=[uuid.uuid4()])).status_code == 404


def test_admin_tasks_list_only_own_for_player(gift_admin_api, gift_admin, user):
    _new_task(gift_admin_api, user)
    Task.objects.create(user=user, title="чужое", description="d", reward=50)
    data = gift_admin_api.get(reverse("gift_admin_player_tasks", args=[user.id])).data
    assert [t["title"] for t in data["tasks"]] == ["Помыть посуду"]
    assert data["player"]["username"] == "player"


def test_player_cannot_use_task_admin_endpoints(api, user):
    assert api.get(reverse("gift_admin_task_requests")).status_code == 403
    assert (
        api.post(
            reverse("gift_admin_player_tasks", args=[user.id]), _payload(), format="json"
        ).status_code
        == 403
    )


def test_gift_admin_tasks_do_not_notify_staff(
    gift_admin_api, user, django_capture_on_commit_callbacks
):
    task_id = _new_task(gift_admin_api, user)["id"]
    layer = MagicMock()
    layer.group_send = AsyncMock()
    with (
        patch("apps.tasks.services.get_channel_layer", return_value=layer),
        django_capture_on_commit_callbacks(execute=True),
    ):
        submit_task_request(user, task_id)
    layer.group_send.assert_not_called()
