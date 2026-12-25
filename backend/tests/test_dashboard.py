"""Виджеты профиля: статистика, ближайший подарок, заявки и достижения с наградами."""

import pytest
from django.urls import reverse

from apps.gifts.models import Gift, GiftPurchase
from apps.slot.models import SlotSpin
from apps.tasks.services import process_task_request, submit_task_request
from apps.users.achievements import BY_ID
from apps.users.models import User, UserAchievement
from apps.users.stats import player_stats

pytestmark = pytest.mark.django_db


def _dashboard(api):
    return api.get(reverse("user_dashboard"))


def _claim(api, code):
    return api.post(reverse("achievement_claim", args=[code]))


def _set_spins(user, spins):
    user.profile.total_spins = spins
    user.profile.save()


def _achievement(api, code):
    return next(a for a in _dashboard(api).data["achievements"] if a["id"] == code)


def test_dashboard_requires_player(gift_admin_api):
    from rest_framework.test import APIClient

    assert APIClient().get(reverse("user_dashboard")).status_code == 401
    assert gift_admin_api.get(reverse("user_dashboard")).status_code == 403


def test_stats_empty_player(user):
    stats = player_stats(user)
    assert stats["spins"] == 0 and stats["total_won"] == 0 and stats["return_percent"] is None
    assert stats["best_win"] == 0 and stats["best_multiplier"] == 0


def test_stats_aggregate_all_spins_not_only_last_50(user):
    for _ in range(60):
        SlotSpin.objects.create(user=user, bet=10, win_amount=5)
    SlotSpin.objects.create(user=user, bet=10, win_amount=125)
    stats = player_stats(user)
    assert stats["total_bet"] == 610 and stats["total_won"] == 425
    assert stats["return_percent"] == 69.7
    assert stats["best_win"] == 125 and stats["best_multiplier"] == 12.5


def test_best_multiplier_rounds_down(user):
    SlotSpin.objects.create(user=user, bet=100, win_amount=999)  # 9.99x
    assert player_stats(user)["best_multiplier"] == 9.9


def test_stats_count_gifts_and_approved_tasks(user, staff, task):
    gift = Gift.objects.create(user=user, name="g", quantity=1)
    GiftPurchase.objects.create(user=user, gift=gift, payment_type="currency")
    process_task_request(submit_task_request(user, task.id).id, staff, "approve")
    other = submit_task_request(user, task.id)
    process_task_request(other.id, staff, "reject")
    stats = player_stats(user)
    assert stats["gifts"] == 1 and stats["tasks_done"] == 1


def test_task_request_counters(api, user, staff, task):
    approved = submit_task_request(user, task.id)
    process_task_request(approved.id, staff, "approve")
    submit_task_request(user, task.id)
    assert _dashboard(api).data["tasks"] == {"pending": 1, "approved": 1, "rejected": 0}


def test_next_gift_selection(api, user, staff):
    assert _dashboard(api).data["next_gift"] is None
    Gift.objects.create(user=user, name="far", price=500, required_spins=50, quantity=1)
    Gift.objects.create(user=user, name="near", price=300, required_spins=30, quantity=1)
    Gift.objects.create(user=user, name="hidden", required_spins=10, quantity=1, is_active=False)
    Gift.objects.create(user=staff, name="foreign", required_spins=5, quantity=1)
    assert _dashboard(api).data["next_gift"]["name"] == "near"
    _set_spins(user, 40)
    assert _dashboard(api).data["next_gift"]["name"] == "far"
    _set_spins(user, 80)  # спин-цели достигнуты -> самый дешёвый подарок
    assert _dashboard(api).data["next_gift"]["name"] == "near"


def test_achievements_progress_states(api, user):
    assert _achievement(api, "first_spin")["status"] == "locked"
    _set_spins(user, 1)
    assert _achievement(api, "first_spin")["status"] == "ready"
    assert _achievement(api, "hundred_spins")["progress"] == 1
    _set_spins(user, 250)
    hundred = _achievement(api, "hundred_spins")
    assert hundred["status"] == "ready" and hundred["progress"] == hundred["target"]


def test_claim_pays_once(api, user):
    _set_spins(user, 1)
    reward = BY_ID["first_spin"].reward
    resp = _claim(api, "first_spin")
    assert resp.status_code == 200 and resp.data["balance"] == 100 + reward
    assert resp.data["achievement"]["status"] == "claimed" and resp.data["reward"] == reward
    assert _claim(api, "first_spin").status_code == 400
    user.profile.refresh_from_db()
    assert user.profile.balance == 100 + reward
    assert UserAchievement.objects.filter(user=user, code="first_spin").count() == 1


def test_claim_requires_condition_and_known_code(api, user):
    assert _claim(api, "first_spin").status_code == 400
    assert _claim(api, "no_such_thing").status_code == 404
    user.profile.refresh_from_db()
    assert user.profile.balance == 100


def test_mega_win_claim_from_big_multiplier(api, user):
    SlotSpin.objects.create(user=user, bet=10, win_amount=99)  # 9.9x — ещё нет
    assert _claim(api, "mega_win").status_code == 400
    SlotSpin.objects.create(user=user, bet=10, win_amount=100)
    assert _claim(api, "mega_win").status_code == 200


def test_claim_is_per_player_and_role_protected(api, gift_admin_api, user, staff):
    _set_spins(user, 1)
    other = User.objects.create_user(username="p2", password="pass12345!")
    assert other.profile.total_spins == 0
    assert _claim(gift_admin_api, "first_spin").status_code == 403
    assert _claim(api, "first_spin").status_code == 200
    assert UserAchievement.objects.filter(user=other).count() == 0
