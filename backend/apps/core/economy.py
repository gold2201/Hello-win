"""Экономические ограничения для админов подарков (значения берутся из settings)."""

from django.conf import settings


def economy_limits() -> dict[str, int]:
    return {
        "spin_cost": settings.ECONOMY_SPIN_COST,
        "min_task_reward": settings.MIN_TASK_REWARD,
        "min_gift_price": settings.MIN_GIFT_PRICE,
        "min_gift_spins": settings.MIN_GIFT_SPINS,
        "max_gift_spins": settings.MAX_GIFT_SPINS,
    }
