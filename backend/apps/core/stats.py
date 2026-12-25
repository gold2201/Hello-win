"""Публичная статистика для главной страницы: только агрегаты и частично скрытые имена."""

from datetime import timedelta
from typing import Any, cast

from django.conf import settings
from django.core.cache import cache
from django.db.models import F, Max
from django.utils import timezone

from apps.gifts.models import GiftPurchase
from apps.slot.models import SlotSpin
from apps.users.models import User

CACHE_KEY = "public_stats"
CACHE_SECONDS = 30
WINDOW = timedelta(hours=24)
BIG_WIN_TIMES_BET = 3  # «крупный» выигрыш — от 3 ставок
WINS_LIMIT = 10


def mask_username(name: str) -> str:
    """«player» -> «pl***», короткие имена показываем только по первой букве."""
    return f"{name[:2] if len(name) > 3 else name[:1]}***"


def _compute() -> dict:
    since = timezone.now() - WINDOW
    recent_wins: list[dict] = []
    if settings.PUBLIC_WINS_FEED:
        spins = (
            SlotSpin.objects.filter(
                created_at__gte=since, win_amount__gte=F("bet") * BIG_WIN_TIMES_BET
            )
            .select_related("user")
            .order_by("-created_at")[:WINS_LIMIT]
        )
        recent_wins = [
            {
                "player": mask_username(spin.user.username),
                "win_amount": spin.win_amount,
                "bet": spin.bet,
                "created_at": spin.created_at,
            }
            for spin in spins
        ]
    biggest = SlotSpin.objects.filter(created_at__gte=since).aggregate(best=Max("win_amount"))
    return {
        "players": User.objects.filter(role=User.Role.PLAYER, is_active=True).count(),
        "gifts_given": GiftPurchase.objects.count(),
        "biggest_win_24h": biggest["best"] or 0,
        "starting_balance": settings.STARTING_BALANCE,
        "recent_wins": recent_wins,
    }


def public_stats() -> dict[Any, Any]:
    return cast(dict[Any, Any], cache.get_or_set(CACHE_KEY, _compute, CACHE_SECONDS))
