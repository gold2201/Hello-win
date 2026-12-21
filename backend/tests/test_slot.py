"""Слот: подсчёт выигрыша, атомарный спин и эндпоинты."""

import pytest
from django.urls import reverse

from apps.slot import services
from apps.slot.models import SlotSpin
from apps.slot.services import BET_OPTIONS, calculate_win, process_spin

pytestmark = pytest.mark.django_db

LOSING = [
    ["🍒", "🍋", "🔔", "💎"],
    ["🍋", "🔔", "💎", "7️"],
    ["🔔", "💎", "7️", "🍒"],
    ["💎", "7️", "🍒", "🍋"],
]


def test_no_runs_no_win():
    result = calculate_win(LOSING, 10)
    assert result["total_win"] == 0 and result["combinations"] == []


def test_row_and_column_both_counted():
    matrix = [row[:] for row in LOSING]
    matrix[0][0] = matrix[0][1] = matrix[1][0] = "🍒"  # строка из 2 и столбец из 2
    result = calculate_win(matrix, 100)
    directions = {c["direction"] for c in result["combinations"]}
    assert directions == {"horizontal", "vertical"}
    assert float(result["total_win"]) == pytest.approx(100 * 0.1 * 2)


def test_process_spin_applies_win_and_records(user, monkeypatch):
    winning = [
        ["💎"] * 4,
        ["🍒", "🍋", "🔔", "7️"],
        ["🍋", "🔔", "7️", "🍒"],
        ["🔔", "7️", "🍒", "🍋"],
    ]
    monkeypatch.setattr(services, "generate_matrix", lambda: winning)
    result = process_spin(user, 10)  # 4 алмаза = x8 → 80
    user.profile.refresh_from_db()
    assert result["win_amount"] == 80
    assert user.profile.balance == 100 - 10 + 80 and user.profile.total_spins == 1
    assert SlotSpin.objects.get(user=user).win_amount == 80


def test_process_spin_loss_and_insufficient_balance(user, monkeypatch):
    monkeypatch.setattr(services, "generate_matrix", lambda: LOSING)
    assert process_spin(user, 5)["balance"] == 95
    user.profile.balance = 4
    user.profile.save()
    with pytest.raises(ValueError):
        process_spin(user, 5)
    assert SlotSpin.objects.filter(user=user).count() == 1


def test_state_lists_bets_and_top_wins(api, user):
    for amount in (0, 5, 50, 20, 10, 30, 40):
        SlotSpin.objects.create(user=user, bet=5, win_amount=amount)
    data = api.get(reverse("slot_state")).data
    assert data["bet_options"] == BET_OPTIONS
    assert [w["win_amount"] for w in data["top_wins"]] == [50, 40, 30, 20, 10]


@pytest.mark.parametrize("bet", BET_OPTIONS)
def test_every_offered_bet_is_accepted(api, bet):
    from apps.users.models import PlayerProfile

    PlayerProfile.objects.update(balance=1000)
    assert api.post(reverse("slot_spin"), {"bet": bet}, format="json").status_code == 200


def test_spin_rejects_missing_or_unknown_bet(api):
    assert api.post(reverse("slot_spin"), {}, format="json").status_code == 400
    assert api.post(reverse("slot_spin"), {"bet": 400}, format="json").status_code == 400
