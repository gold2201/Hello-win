"""
Реестр достижений и выдача наград.

Как добавить своё достижение:
1. Допишите Achievement в ACHIEVEMENTS (metric — ключ из player_stats() в stats.py).
2. На фронте добавьте картинку по id в frontend/src/utils/achievements.js.
Награда разовая: игрок сам нажимает «Забрать», сервер перепроверяет условие.
"""

from dataclasses import dataclass

from django.db import transaction

from .models import UserAchievement
from .services import credit_user, lock_profile
from .stats import player_stats


@dataclass(frozen=True)
class Achievement:
    id: str
    title: str
    description: str
    metric: str  # ключ из player_stats()
    target: float  # значение метрики, с которого достижение выполнено
    reward: int  # монеты


ACHIEVEMENTS: list[Achievement] = [
    Achievement("first_spin", "Первый хомяк", "Сделай первый спин", "spins", 1, 25),
    Achievement("hundred_spins", "Заядлый депер", "Сделай 100 спинов", "spins", 100, 50),
    Achievement(
        "mega_win",
        "Мегазанос",
        "Выиграй за один спин в 10 раз больше ставки",
        "best_multiplier",
        10,
        100,
    ),
]
BY_ID = {a.id: a for a in ACHIEVEMENTS}


class UnknownAchievementError(LookupError):
    pass


def achievements_state(user, stats: dict | None = None) -> list[dict]:
    """Состояние каждого достижения: locked (в процессе) / ready (можно забрать) / claimed."""
    stats = stats if stats is not None else player_stats(user)
    claimed = set(UserAchievement.objects.filter(user=user).values_list("code", flat=True))
    result = []
    for a in ACHIEVEMENTS:
        value = stats.get(a.metric) or 0
        state = "claimed" if a.id in claimed else ("ready" if value >= a.target else "locked")

        result.append(
            {
                "id": a.id,
                "title": a.title,
                "description": a.description,
                "reward": a.reward,
                "target": a.target,
                "progress": min(value, a.target),
                "status": state,
            }
        )
    return result


@transaction.atomic
def claim_achievement(user, code: str) -> int:
    """Выдаёт награду один раз; возвращает новый баланс. Бросает UnknownAchievementError / ValueError."""
    achievement = BY_ID.get(code)
    if achievement is None:
        raise UnknownAchievementError("Достижение не найдено")
    lock_profile(user)  # сериализует параллельные нажатия «Забрать»
    if UserAchievement.objects.filter(user=user, code=code).exists():
        raise ValueError("Награда уже получена")
    if (player_stats(user).get(achievement.metric) or 0) < achievement.target:
        raise ValueError("Условие достижения ещё не выполнено")
    UserAchievement.objects.create(user=user, code=code, reward=achievement.reward)
    return credit_user(user, achievement.reward).balance
