"""Сборка данных для боковых виджетов профиля одним запросом."""

from django.db.models import Count

from apps.gifts.models import Gift
from apps.gifts.serializers import GiftReadSerializer
from apps.tasks.models import TaskRequest

from .achievements import achievements_state
from .stats import player_stats


def next_gift(user, total_spins: int):
    """Ближайший подарок: с наименьшим числом спинов выше текущего, иначе самый дешёвый."""
    gifts = Gift.objects.filter(user=user, is_active=True, quantity__gt=0)
    return (
        gifts.filter(required_spins__gt=total_spins).order_by("required_spins").first()
        or gifts.order_by("price").first()
    )


def build_dashboard(user, request) -> dict:
    stats = player_stats(user)
    rows = TaskRequest.objects.filter(user=user).values("status").annotate(n=Count("id"))
    counts = {row["status"]: row["n"] for row in rows}
    gift = next_gift(user, stats["spins"])
    return {
        "stats": stats,
        "tasks": {key: counts.get(key, 0) for key in ("pending", "approved", "rejected")},
        "achievements": achievements_state(user, stats),
        "next_gift": GiftReadSerializer(gift, context={"request": request}).data if gift else None,
    }
