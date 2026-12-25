"""Публичная статистика главной: доступ без токена, агрегаты, скрытые имена, отключение ленты."""

from datetime import timedelta

import pytest
from django.core.cache import cache
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from apps.core.stats import mask_username
from apps.gifts.models import Gift, GiftPurchase
from apps.slot.models import SlotSpin
from apps.users.models import User

pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


def _get():
    return APIClient().get(reverse("public_stats"))


@pytest.mark.parametrize(
    ("name", "masked"), [("player", "pl***"), ("abc", "a***"), ("ab", "a***"), ("x", "x***")]
)
def test_mask_username(name, masked):
    assert mask_username(name) == masked


def test_public_without_token_even_with_garbage_token():
    client = APIClient()
    client.credentials(HTTP_AUTHORIZATION="Bearer garbage")
    assert client.get(reverse("public_stats")).status_code == 200


def test_counts_only_active_players_and_given_gifts(user, gift_admin, settings):
    User.objects.create_user(username="ghost", password="pass12345!", is_active=False)
    gift = Gift.objects.create(user=user, name="g", quantity=1)
    GiftPurchase.objects.create(user=user, gift=gift, payment_type="currency")
    data = _get().data
    assert data["players"] == 1 and data["gifts_given"] == 1
    assert data["starting_balance"] == settings.STARTING_BALANCE


def test_recent_wins_only_big_recent_and_masked(user):
    SlotSpin.objects.create(user=user, bet=10, win_amount=30)  # ровно x3 — попадает
    SlotSpin.objects.create(user=user, bet=10, win_amount=29)  # меньше x3 — нет
    old = SlotSpin.objects.create(user=user, bet=10, win_amount=500)
    SlotSpin.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=2))
    data = _get().data
    assert [w["win_amount"] for w in data["recent_wins"]] == [30]
    assert data["recent_wins"][0]["player"] == "pl***" and "player" not in str(data)
    assert data["biggest_win_24h"] == 30


def test_feed_can_be_disabled_but_counters_stay(user, settings):
    settings.PUBLIC_WINS_FEED = False
    SlotSpin.objects.create(user=user, bet=10, win_amount=100)
    data = _get().data
    assert data["recent_wins"] == [] and data["players"] == 1


def test_response_is_cached(user):
    assert _get().data["recent_wins"] == []
    SlotSpin.objects.create(user=user, bet=10, win_amount=100)
    assert _get().data["recent_wins"] == []  # старый ответ из кэша
    cache.clear()
    assert len(_get().data["recent_wins"]) == 1
