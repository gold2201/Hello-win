"""Юнит-тесты чистой логики слота (без БД)."""

from decimal import Decimal

from apps.slot.services import _find_runs, calculate_win, generate_matrix


def test_matrix_is_4x4():
    matrix = generate_matrix()
    assert len(matrix) == 4 and all(len(row) == 4 for row in matrix)


def test_find_runs():
    assert _find_runs(["a", "a", "b", "b"]) == [("a", 2, 0), ("b", 2, 2)]
    assert _find_runs(["a", "a", "a", "a"]) == [("a", 4, 0)]
    assert _find_runs(["a", "b", "a", "b"]) == []


def test_calculate_win_four_cherries_row():
    matrix = [["🍒"] * 4, ["🍋", "🔔", "💎", "🍋"]]
    matrix += [["🔔", "💎", "🍋", "🔔"], ["💎", "🍋", "🔔", "💎"]]
    result = calculate_win(matrix, 10)
    assert result["total_win"] == Decimal("15.0")
    assert result["combinations"][0]["length"] == 4
