"""Роли: регистрация игрока/админа подарков, ключи, разграничение доступа, таймаут мини-игры."""

import re

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from apps.users.models import PlayerProfile, User
from apps.users.services import claim_minigame_reward

pytestmark = pytest.mark.django_db
KEY_RE = re.compile(r"^HW-[2-9A-HJ-NP-Z]{4}-[2-9A-HJ-NP-Z]{4}$")


def _register(username="newbie", role=None):
    payload = {
        "username": username,
        "password": "Str0ng-pass!",
        "password_confirm": "Str0ng-pass!",
    }
    if role:
        payload["role"] = role
    return APIClient().post(reverse("register"), payload, format="json")


def test_register_defaults_to_player_with_key_and_profile():
    resp = _register()
    assert resp.status_code == 201
    assert resp.data["user"]["role"] == "player"
    assert KEY_RE.match(resp.data["user"]["link_key"])
    assert PlayerProfile.objects.filter(user__username="newbie").exists()


def test_register_gift_admin_has_no_profile_and_no_key():
    resp = _register(role="gift_admin")
    assert resp.status_code == 201
    assert resp.data["user"]["role"] == "gift_admin"
    assert resp.data["user"]["link_key"] is None
    assert not PlayerProfile.objects.filter(user__username="newbie").exists()


def test_register_rejects_unknown_role():
    assert _register(role="superhero").status_code == 400


def test_keys_are_unique():
    keys = {
        User.objects.create_user(username=f"u{i}", password="x" * 12).link_key for i in range(20)
    }
    assert len(keys) == 20


def test_me_works_for_both_roles(api, gift_admin_api):
    assert api.get(reverse("user_me")).data["role"] == "player"
    data = gift_admin_api.get(reverse("user_me")).data
    assert data["role"] == "gift_admin"
    # у админа подарков нет игрового профиля: игровые поля пустые, таймаут мини-игры нулевой
    assert data["balance"] is None and data["total_spins"] is None
    assert data["minigame_retry_after"] == 0


@pytest.mark.parametrize(
    "name",
    ["slot_state", "gift_list", "task_list", "user_profile", "user_task_request_list", "my_admins"],
)
def test_gift_admin_cannot_use_player_endpoints(gift_admin_api, name):
    assert gift_admin_api.get(reverse(name)).status_code == 403


def test_gift_admin_cannot_play_or_regenerate_key(gift_admin_api):
    assert gift_admin_api.post(reverse("minigame_reward")).status_code == 403
    assert gift_admin_api.post(reverse("slot_spin"), {"bet": 5}, format="json").status_code == 403
    assert gift_admin_api.post(reverse("link_key_regenerate")).status_code == 403


def test_player_cannot_use_gift_admin_endpoints(api):
    assert api.get(reverse("gift_admin_players")).status_code == 403
    resp = api.post(reverse("gift_admin_players"), {"link_key": "x"}, format="json")
    assert resp.status_code == 403


def test_regenerate_key_changes_it(api, user):
    old = user.link_key
    resp = api.post(reverse("link_key_regenerate"))
    user.refresh_from_db()
    assert resp.status_code == 200 and resp.data["link_key"] == user.link_key != old
    assert KEY_RE.match(user.link_key)


def test_minigame_retry_after_exposed_in_me(api, user):
    assert api.get(reverse("user_me")).data["minigame_retry_after"] == 0
    claim_minigame_reward(user)
    assert api.get(reverse("user_me")).data["minigame_retry_after"] > 0


def test_minigame_reward_response_contains_cooldown(api, settings):
    resp = api.post(reverse("minigame_reward"))
    assert resp.status_code == 200
    assert resp.data["retry_after"] == settings.MINIGAME_COOLDOWN_SECONDS
