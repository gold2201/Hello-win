"""Слот: атомарный спин, эндпоинты, состояние с таблицей выплат."""

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.slot import services
from apps.slot.models import SlotSpin
from apps.slot.services import BET_OPTIONS, SYMBOLS, _get_multiplier, calculate_win, process_spin
from apps.users.models import PlayerProfile

pytestmark = pytest.mark.django_db

CHERRY, LEMON, BELL, DIAMOND, SEVEN = (s["symbol"] for s in SYMBOLS)

LOSING = [
    [CHERRY, LEMON, BELL, DIAMOND],
    [LEMON, BELL, DIAMOND, SEVEN],
    [BELL, DIAMOND, SEVEN, CHERRY],
    [DIAMOND, SEVEN, CHERRY, LEMON],
]
FOUR_DIAMONDS_ROW = [
    [DIAMOND] * 4,
    [CHERRY, LEMON, BELL, SEVEN],
    [LEMON, BELL, SEVEN, CHERRY],
    [BELL, SEVEN, CHERRY, LEMON],
]
ROW_AND_COLUMN = [
    [CHERRY, CHERRY, CHERRY, LEMON],
    [CHERRY, BELL, DIAMOND, SEVEN],
    [CHERRY, DIAMOND, SEVEN, BELL],
    [BELL, SEVEN, LEMON, DIAMOND],
]


def test_no_runs_no_win():
    result = calculate_win(LOSING, 10)
    assert result["total_win"] == 0 and result["combinations"] == []


def test_row_and_column_both_counted():
    result = calculate_win(ROW_AND_COLUMN, 100)
    assert {c["direction"] for c in result["combinations"]} == {"horizontal", "vertical"}
    assert result["total_win"] == 2 * 100 * _get_multiplier(CHERRY, 3)


def test_process_spin_applies_win_and_records(user, monkeypatch):
    monkeypatch.setattr(services, "generate_matrix", lambda: FOUR_DIAMONDS_ROW)
    expected = int(Decimal(10) * _get_multiplier(DIAMOND, 4))
    result = process_spin(user, 10)
    user.profile.refresh_from_db()
    assert result["win_amount"] == expected
    assert user.profile.balance == 100 - 10 + expected and user.profile.total_spins == 1
    assert SlotSpin.objects.get(user=user).win_amount == expected


def test_process_spin_loss_and_insufficient_balance(user, monkeypatch):
    monkeypatch.setattr(services, "generate_matrix", lambda: LOSING)
    assert process_spin(user, 5)["balance"] == 95
    user.profile.balance = 4
    user.profile.save()
    with pytest.raises(ValueError):
        process_spin(user, 5)
    assert SlotSpin.objects.filter(user=user).count() == 1


def test_state_lists_bets_paytable_and_top_wins(api, user):
    for amount in (0, 5, 50, 20, 10, 30, 40):
        SlotSpin.objects.create(user=user, bet=5, win_amount=amount)
    data = api.get(reverse("slot_state")).data
    assert data["bet_options"] == BET_OPTIONS
    assert [w["win_amount"] for w in data["top_wins"]] == [50, 40, 30, 20, 10]
    assert len(data["paytable"]) == 5 and all(
        "2" not in row["multipliers"] for row in data["paytable"]
    )


@pytest.mark.parametrize("bet", BET_OPTIONS)
def test_every_offered_bet_is_accepted(api, bet):
    PlayerProfile.objects.update(balance=1000)
    assert api.post(reverse("slot_spin"), {"bet": bet}, format="json").status_code == 200


def test_spin_rejects_missing_or_unknown_bet(api):
    assert api.post(reverse("slot_spin"), {}, format="json").status_code == 400
    assert api.post(reverse("slot_spin"), {"bet": 400}, format="json").status_code == 400
