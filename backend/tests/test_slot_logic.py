"""Юнит-тесты чистой логики слота и экономики (без БД)."""

import itertools
from decimal import Decimal

import pytest

from apps.slot.services import (
    BET_OPTIONS,
    SYMBOLS,
    _find_runs,
    _get_multiplier,
    calculate_win,
    generate_matrix,
    paytable,
)

CHERRY, LEMON, BELL, DIAMOND, SEVEN = (s["symbol"] for s in SYMBOLS)


def test_matrix_is_4x4():
    matrix = generate_matrix()
    assert len(matrix) == 4 and all(len(row) == 4 for row in matrix)


def test_find_runs():
    assert _find_runs(["a", "a", "b", "b"]) == [("a", 2, 0), ("b", 2, 2)]
    assert _find_runs(["a", "a", "a", "a"]) == [("a", 4, 0)]
    assert _find_runs(["a", "b", "a", "b"]) == []


def test_pairs_do_not_pay():
    matrix = [
        [CHERRY, CHERRY, LEMON, LEMON],
        [BELL, DIAMOND, SEVEN, BELL],
        [DIAMOND, BELL, CHERRY, SEVEN],
        [SEVEN, LEMON, DIAMOND, CHERRY],
    ]
    result = calculate_win(matrix, 100)
    assert result["total_win"] == 0 and result["combinations"] == []


def test_four_in_row_pays_table_value():
    matrix = [
        [CHERRY] * 4,
        [LEMON, BELL, DIAMOND, LEMON],
        [BELL, DIAMOND, LEMON, BELL],
        [DIAMOND, LEMON, BELL, DIAMOND],
    ]
    result = calculate_win(matrix, 10)
    assert result["total_win"] == Decimal(10) * _get_multiplier(CHERRY, 4)
    assert len(result["combinations"]) == 1 and result["combinations"][0]["length"] == 4


def test_rtp_is_about_95_percent():
    """Точное матожидание: 8 линий (4 строки + 4 столбца), символы независимы."""
    weights = {s["symbol"]: s["weight"] for s in SYMBOLS}
    total = sum(weights.values())
    expected_per_line = 0.0
    for line in itertools.product(weights, repeat=4):
        probability = 1.0
        for symbol in line:
            probability *= weights[symbol] / total
        expected_per_line += probability * sum(
            float(_get_multiplier(sym, length)) for sym, length, _ in _find_runs(list(line))
        )
    assert 0.94 <= 8 * expected_per_line <= 0.96


@pytest.mark.parametrize("bet", BET_OPTIONS)
def test_every_payout_is_whole_coins(bet):
    for symbol in SYMBOLS:
        for multiplier in symbol["multipliers"].values():
            assert (Decimal(bet) * multiplier) % 1 == 0


def test_paytable_lists_only_paying_runs():
    table = paytable()
    assert len(table) == 5
    for row in table:
        assert row["id"] and set(row["multipliers"]) == {"3", "4"}
