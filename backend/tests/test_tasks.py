"""Задания: API игрока и администратора, начисление, уведомления."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from django.urls import reverse

from apps.tasks.models import TaskRequest
from apps.tasks.services import ADMIN_GROUP, process_task_request, submit_task_request

pytestmark = pytest.mark.django_db


def test_user_creates_request_and_sees_it(api, task):
    resp = api.post(reverse("task_request_create"), {"task_id": str(task.id)}, format="json")
    assert resp.status_code == 201 and resp.data["status"] == "pending"
    assert (
        api.post(
            reverse("task_request_create"), {"task_id": str(task.id)}, format="json"
        ).status_code
        == 400
    )
    mine = api.get(reverse("user_task_request_list")).data
    assert len(mine) == 1 and mine[0]["task"] == task.id or str(mine[0]["task"]) == str(task.id)


def test_unknown_task_is_404(api):
    import uuid

    resp = api.post(reverse("task_request_create"), {"task_id": str(uuid.uuid4())}, format="json")
    assert resp.status_code == 404


def test_new_request_allowed_after_previous_processed(user, staff, task):
    first = submit_task_request(user, task.id)
    process_task_request(first.id, staff, "reject")
    assert submit_task_request(user, task.id).id != first.id


def test_admin_endpoints_forbidden_for_regular_user(api, user, task):
    req = submit_task_request(user, task.id)
    assert api.get(reverse("admin_task_request_list")).status_code == 403
    url = reverse("admin_task_request_process", args=[req.id])
    assert api.post(url, {"action": "approve"}, format="json").status_code == 403


def test_admin_list_filter_and_process(staff_api, user, task):
    req = submit_task_request(user, task.id)
    assert len(staff_api.get(reverse("admin_task_request_list"), {"status": "pending"}).data) == 1
    assert staff_api.get(reverse("admin_task_request_list"), {"status": "approved"}).data == []

    url = reverse("admin_task_request_process", args=[req.id])
    assert staff_api.post(url, {"action": "explode"}, format="json").status_code == 400
    resp = staff_api.post(url, {"action": "approve"}, format="json")
    assert resp.status_code == 200 and resp.data["status"] == "approved"
    assert staff_api.post(url, {"action": "approve"}, format="json").status_code == 400
    user.profile.refresh_from_db()
    assert user.profile.balance == 150


def test_reject_does_not_credit_and_records_admin(user, staff, task):
    req = process_task_request(submit_task_request(user, task.id).id, staff, "reject")
    user.profile.refresh_from_db()
    assert user.profile.balance == 100
    assert req.status == "rejected" and req.processed_by == staff and req.processed_at


def test_process_unknown_request_raises(staff):
    import uuid

    with pytest.raises(TaskRequest.DoesNotExist):
        process_task_request(uuid.uuid4(), staff, "approve")


def test_admins_notified_only_after_commit(user, task, django_capture_on_commit_callbacks):
    layer = MagicMock()
    layer.group_send = AsyncMock()
    with patch("apps.tasks.services.get_channel_layer", return_value=layer):
        with django_capture_on_commit_callbacks(execute=False) as callbacks:
            submit_task_request(user, task.id)
        layer.group_send.assert_not_called()
        for callback in callbacks:
            callback()
    group, message = layer.group_send.call_args.args
    assert group == ADMIN_GROUP and message["type"] == "new_task_request"
    assert message["data"]["status"] == "pending"


def test_notification_failure_does_not_break_request(
    user, task, django_capture_on_commit_callbacks
):
    with (
        patch("apps.tasks.services.get_channel_layer", side_effect=RuntimeError("down")),
        django_capture_on_commit_callbacks(execute=True),
    ):
        req = submit_task_request(user, task.id)
    assert TaskRequest.objects.filter(pk=req.pk).exists()
