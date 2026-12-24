"""Личная статистика игрока (по всем спинам, а не только по последним 50)."""

import math

from django.db.models import ExpressionWrapper, F, FloatField, Max, Sum

from apps.gifts.models import GiftPurchase
from apps.slot.models import SlotSpin
from apps.tasks.models import TaskRequest

from .models import PlayerProfile


def player_stats(user) -> dict:
    """Метрики игрока. Ключи используются в реестре достижений (achievements.py)."""
    agg = SlotSpin.objects.filter(user=user).aggregate(
        total_bet=Sum("bet"),
        total_won=Sum("win_amount"),
        best_win=Max("win_amount"),
        best_multiplier=Max(
            ExpressionWrapper(F("win_amount") * 1.0 / F("bet"), output_field=FloatField())
        ),
    )
    total_bet = agg["total_bet"] or 0
    total_won = agg["total_won"] or 0
    # округляем вниз, чтобы «9.96x» не засчитывалось как «10x»
    best_multiplier = math.floor(float(agg["best_multiplier"] or 0) * 10) / 10
    spins = (
        PlayerProfile.objects.filter(user=user).values_list("total_spins", flat=True).first() or 0
    )
    return {
        "spins": spins,
        "total_bet": total_bet,
        "total_won": total_won,
        "return_percent": round(total_won / total_bet * 100, 1) if total_bet else None,
        "best_win": agg["best_win"] or 0,
        "best_multiplier": best_multiplier,
        "gifts": GiftPurchase.objects.filter(user=user).count(),
        "tasks_done": TaskRequest.objects.filter(user=user, status="approved").count(),
    }
