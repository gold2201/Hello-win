"""Профиль, история и награда мини-игры."""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.slot.models import SlotSpin
from apps.users.services import CooldownError, claim_minigame_reward, credit_user

pytestmark = pytest.mark.django_db


def test_me_is_light_and_profile_has_history(api, user):
    assert "spin_history" not in api.get(reverse("user_me")).data
    for i in range(55):
        SlotSpin.objects.create(user=user, bet=5, win_amount=i)
    history = api.get(reverse("user_profile")).data["spin_history"]
    assert len(history) == 50
    assert history[0]["created_at"] >= history[-1]["created_at"]


def test_profile_does_not_leak_other_users_spins(api, staff):
    SlotSpin.objects.create(user=staff, bet=5, win_amount=1)
    assert api.get(reverse("user_profile")).data["spin_history"] == []


def test_credit_user_adds_balance(user):
    assert credit_user(user, 25).balance == 125


def test_minigame_cooldown_expires(user, settings):
    settings.MINIGAME_COOLDOWN_SECONDS = 30
    t0 = timezone.now()
    claim_minigame_reward(user, now=t0)
    with pytest.raises(CooldownError) as exc:
        claim_minigame_reward(user, now=t0 + timedelta(seconds=10))
    assert 1 <= exc.value.retry_after <= 21
    profile = claim_minigame_reward(user, now=t0 + timedelta(seconds=31))
    assert profile.balance == 100 + 2 * settings.MINIGAME_REWARD


def test_minigame_endpoint_returns_retry_after(api):
    assert api.post(reverse("minigame_reward")).status_code == 200
    resp = api.post(reverse("minigame_reward"))
    assert resp.status_code == 429 and resp.data["retry_after"] > 0
