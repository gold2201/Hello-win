"""Операции над профилем игрока: блокировка, начисление, награда мини-игры, ключ привязки."""

import math
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .keys import generate_unique_link_key
from .models import PlayerProfile


class CooldownError(ValueError):
    def __init__(self, retry_after: int):
        super().__init__("Слишком рано, подожди немного")
        self.retry_after = retry_after


def lock_profile(user) -> PlayerProfile:
    """Профиль с блокировкой строки; вызывать только внутри transaction.atomic."""
    return PlayerProfile.objects.select_for_update().get(user=user)


@transaction.atomic
def credit_user(user, amount: int) -> PlayerProfile:
    profile = lock_profile(user)
    profile.balance += amount
    profile.save(update_fields=["balance", "updated_at"])
    return profile


def minigame_retry_after(profile: PlayerProfile, now=None) -> int:
    """Сколько секунд осталось до следующей награды мини-игры (0 — можно играть)."""
    last = profile.last_minigame_reward_at
    if not last:
        return 0
    now = now or timezone.now()
    remaining = timedelta(seconds=settings.MINIGAME_COOLDOWN_SECONDS) - (now - last)
    return max(0, math.ceil(remaining.total_seconds()))


@transaction.atomic
def claim_minigame_reward(user, now=None) -> PlayerProfile:
    """Начисляет награду мини-игры не чаще, чем раз в MINIGAME_COOLDOWN_SECONDS."""
    now = now or timezone.now()
    profile = lock_profile(user)
    retry_after = minigame_retry_after(profile, now)
    if retry_after:
        raise CooldownError(retry_after)
    profile.balance += settings.MINIGAME_REWARD
    profile.last_minigame_reward_at = now
    profile.save(update_fields=["balance", "last_minigame_reward_at", "updated_at"])
    return profile


def regenerate_link_key(user) -> str:
    """Выдаёт игроку новый ключ (уже подключённые админы остаются подключёнными)."""
    user.link_key = generate_unique_link_key()
    user.save(update_fields=["link_key", "updated_at"])
    return user.link_key
