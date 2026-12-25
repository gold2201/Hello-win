"""WebSocket уведомлений: доступ только для персонала с валидным JWT."""

import pytest
from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from channels.testing import WebsocketCommunicator
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken

from apps.tasks.services import ADMIN_GROUP
from config.asgi import application

pytestmark = pytest.mark.django_db(transaction=True)


def _connect(token):
    async def run():
        path = "/ws/notifications/" + (f"?token={token}" if token else "")
        comm = WebsocketCommunicator(application, path)
        connected, _ = await comm.connect()
        await comm.disconnect() if connected else None
        return connected

    return async_to_sync(run)()


def test_staff_with_valid_token_connects_and_receives(staff):
    async def run():
        comm = WebsocketCommunicator(
            application, f"/ws/notifications/?token={AccessToken.for_user(staff)}"
        )
        assert (await comm.connect())[0]
        await get_channel_layer().group_send(
            ADMIN_GROUP, {"type": "new_task_request", "data": {"a": 1}}
        )
        assert await comm.receive_json_from() == {"a": 1}
        await comm.disconnect()

    async_to_sync(run)()


def test_regular_user_anonymous_and_bad_tokens_rejected(user, staff):
    assert _connect(str(AccessToken.for_user(user))) is False
    assert _connect(None) is False
    assert _connect("garbage") is False
    assert _connect(str(RefreshToken.for_user(staff))) is False  # refresh вместо access


def test_inactive_staff_rejected(staff):
    staff.is_active = False
    staff.save()
    assert _connect(str(AccessToken.for_user(staff))) is False
