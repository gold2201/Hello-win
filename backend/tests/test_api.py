"""Небольшие интеграционные тесты ключевых сценариев."""

import pytest
from django.urls import reverse

from apps.gifts.models import Gift
from apps.tasks.models import Task
from apps.tasks.services import process_task_request, submit_task_request
from apps.users.models import User

pytestmark = pytest.mark.django_db


def test_register_creates_profile_with_starting_balance(client):
    resp = client.post(
        reverse("register"),
        {"username": "newbie", "password": "Str0ng-pass!", "password_confirm": "Str0ng-pass!"},
        content_type="application/json",
    )
    assert resp.status_code == 201
    assert User.objects.get(username="newbie").profile.balance == 100


def test_spin_updates_balance_and_rejects_bad_bet(api, user):
    assert api.post(reverse("slot_spin"), {"bet": 7}).status_code == 400
    resp = api.post(reverse("slot_spin"), {"bet": 5})
    assert resp.status_code == 200
    user.profile.refresh_from_db()
    assert user.profile.balance == resp.data["balance"]
    assert user.profile.total_spins == 1


def test_spin_requires_enough_balance(api, user):
    user.profile.balance = 0
    user.profile.save()
    assert api.post(reverse("slot_spin"), {"bet": 5}).status_code == 400


def test_minigame_reward_has_cooldown(api, user):
    assert api.post(reverse("minigame_reward")).status_code == 200
    assert api.post(reverse("minigame_reward")).status_code == 429


def test_cannot_buy_foreign_gift(api, user):
    other = User.objects.create_user(username="other", password="pass12345!")
    gift = Gift.objects.create(user=other, name="X", price=1, quantity=1)
    resp = api.post(reverse("gift_buy", args=[gift.id]), {"payment_type": "currency"})
    assert resp.status_code == 404


def test_buy_gift_with_coins(api, user):
    gift = Gift.objects.create(user=user, name="Cup", price=40, quantity=1)
    resp = api.post(reverse("gift_buy", args=[gift.id]), {"payment_type": "currency"})
    assert resp.status_code == 200 and resp.data["balance"] == 60
    gift.refresh_from_db()
    assert gift.quantity == 0 and not gift.is_active


def test_task_flow_no_duplicates_and_single_payout(user):
    admin = User.objects.create_user(username="boss", password="pass12345!", is_staff=True)
    task = Task.objects.create(title="T", description="d", reward=50)
    req = submit_task_request(user, task.id)
    with pytest.raises(ValueError):
        submit_task_request(user, task.id)
    process_task_request(req.id, admin, "approve")
    with pytest.raises(ValueError):
        process_task_request(req.id, admin, "approve")
    user.profile.refresh_from_db()
    assert user.profile.balance == 150
