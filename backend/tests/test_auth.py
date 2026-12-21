"""Регистрация, вход, обновление и отзыв токенов."""

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.users.models import User

pytestmark = pytest.mark.django_db
STRONG = "Str0ng-pass!"


def _register(client, **overrides):
    payload = {"username": "newbie", "password": STRONG, "password_confirm": STRONG, **overrides}
    return client.post(reverse("register"), payload, format="json")


def test_register_returns_tokens_and_user():
    resp = _register(APIClient())
    assert resp.status_code == 201
    assert {"access", "refresh", "user"} <= resp.data.keys()
    assert resp.data["user"]["balance"] == 100


def test_register_rejects_password_mismatch_weak_and_duplicate():
    client = APIClient()
    assert _register(client, password_confirm="other").status_code == 400
    assert _register(client, password="12345678", password_confirm="12345678").status_code == 400
    assert _register(client).status_code == 201
    assert _register(client).status_code == 400


def test_login_success_and_failure(user):
    client = APIClient()
    ok = client.post(
        reverse("login"), {"username": "player", "password": "pass12345!"}, format="json"
    )
    assert ok.status_code == 200 and ok.data["user"]["username"] == "player"
    bad = client.post(reverse("login"), {"username": "player", "password": "nope"}, format="json")
    assert bad.status_code == 401


def test_refresh_rotates_and_logout_blacklists(user):
    client = APIClient()
    tokens = client.post(
        reverse("login"), {"username": "player", "password": "pass12345!"}, format="json"
    ).data
    refreshed = client.post(reverse("token_refresh"), {"refresh": tokens["refresh"]}, format="json")
    assert refreshed.status_code == 200 and refreshed.data["refresh"] != tokens["refresh"]

    client.credentials(HTTP_AUTHORIZATION=f"Bearer {refreshed.data['access']}")
    assert (
        client.post(
            reverse("logout"), {"refresh": refreshed.data["refresh"]}, format="json"
        ).status_code
        == 204
    )
    reuse = client.post(
        reverse("token_refresh"), {"refresh": refreshed.data["refresh"]}, format="json"
    )
    assert reuse.status_code == 401


def test_logout_requires_auth_and_valid_token(user):
    assert APIClient().post(reverse("logout"), {"refresh": "x"}, format="json").status_code == 401
    client = APIClient()
    client.force_authenticate(user)
    assert client.post(reverse("logout"), {"refresh": "garbage"}, format="json").status_code == 400


@pytest.mark.parametrize(
    "name", ["user_me", "user_profile", "slot_state", "gift_list", "task_list"]
)
def test_private_endpoints_require_auth(name):
    assert APIClient().get(reverse(name)).status_code == 401


def test_new_user_gets_profile_with_starting_balance():
    user = User.objects.create_user(username="x", password="pass12345!")
    assert user.profile.balance == 100 and user.profile.total_spins == 0
