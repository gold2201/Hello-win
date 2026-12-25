"""Игровая логика слота 4x4: генерация поля, подсчёт выигрыша, атомарный спин."""

import random
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, TypedDict

from django.db import transaction

from apps.users.services import lock_profile

from .models import SlotSpin

SIZE = 4
BET_OPTIONS = [5, 10, 25, 50, 100]
_rng = random.SystemRandom()


class SymbolConfig(TypedDict):
    symbol: str
    weight: int
    multipliers: dict[int, Decimal]


def _mult(a: str, b: str, c: str) -> dict[int, Decimal]:
    return {2: Decimal(a), 3: Decimal(b), 4: Decimal(c)}


SYMBOLS: list[SymbolConfig] = [
    {"symbol": "🍒", "weight": 30, "multipliers": _mult("0.1", "0.4", "1.5")},
    {"symbol": "🍋", "weight": 25, "multipliers": _mult("0.2", "0.6", "2.0")},
    {"symbol": "🔔", "weight": 20, "multipliers": _mult("0.3", "1.2", "4.0")},
    {"symbol": "💎", "weight": 15, "multipliers": _mult("0.4", "1.5", "8.0")},
    {"symbol": "7️", "weight": 10, "multipliers": _mult("0.7", "2.0", "15.0")},
]
_SYMBOL_NAMES = [s["symbol"] for s in SYMBOLS]
_WEIGHTS = [s["weight"] for s in SYMBOLS]
_MULTIPLIERS = {s["symbol"]: s["multipliers"] for s in SYMBOLS}


def generate_matrix() -> list[list[str]]:
    return [_rng.choices(_SYMBOL_NAMES, weights=_WEIGHTS, k=SIZE) for _ in range(SIZE)]


def _get_multiplier(symbol: str, length: int) -> Decimal:
    return _MULTIPLIERS.get(symbol, {}).get(length, Decimal("0"))


def _find_runs(line: list[str]) -> list[tuple[str, int, int]]:
    """Серии из >=2 одинаковых символов подряд: (символ, длина, стартовый индекс)."""
    runs: list[tuple[str, int, int]] = []
    start = 0
    for i in range(1, len(line) + 1):
        if i == len(line) or line[i] != line[start]:
            if i - start >= 2:
                runs.append((line[start], i - start, start))
            start = i
    return runs


def calculate_win(matrix: list[list[str]], bet: int) -> dict[str, Any]:
    lines = [("horizontal", i, row) for i, row in enumerate(matrix)]
    lines += [("vertical", c, [row[c] for row in matrix]) for c in range(SIZE)]

    combinations: list[dict[str, Any]] = []
    total_win = Decimal("0")
    total_multiplier = Decimal("0")
    for direction, index, line in lines:
        for symbol, length, start in _find_runs(line):
            multiplier = _get_multiplier(symbol, length)
            win = Decimal(bet) * multiplier
            combinations.append(
                {
                    "direction": direction,
                    "index": index,
                    "start_index": start,
                    "symbol": symbol,
                    "length": length,
                    "multiplier": float(multiplier),
                    "win_amount": float(win),
                }
            )
            total_win += win
            total_multiplier += multiplier
    return {
        "combinations": combinations,
        "total_win": total_win,
        "total_multiplier": total_multiplier,
    }


@transaction.atomic
def process_spin(user, bet: int) -> dict[str, Any]:
    profile = lock_profile(user)
    if profile.balance < bet:
        raise ValueError("Недостаточно монет для ставки")

    matrix = generate_matrix()
    result = calculate_win(matrix, bet)
    win = int(result["total_win"].quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    multiplier = (Decimal(win) / Decimal(bet)).quantize(Decimal("0.01"))

    profile.balance += win - bet
    profile.total_spins += 1
    profile.save(update_fields=["balance", "total_spins", "updated_at"])
    SlotSpin.objects.create(user=user, bet=bet, win_amount=win)

    return {
        "matrix": matrix,
        "win_amount": win,
        "total_win_multiplier": multiplier,
        "balance": profile.balance,
        "total_spins": profile.total_spins,
        "combinations": result["combinations"],
    }
