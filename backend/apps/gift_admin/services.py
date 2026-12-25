"""Привязка админа к игроку по ключу и выборки для панели админа."""

from django.db.models import Count

from apps.gifts.models import Gift
from apps.users.keys import normalize_link_key
from apps.users.models import User

from .models import GiftAdminLink


class PlayerKeyNotFoundError(LookupError):
    pass


def link_player(admin, raw_key: str) -> GiftAdminLink:
    """Подключает игрока по ключу. Бросает PlayerKeyNotFoundError / ValueError."""
    key = normalize_link_key(raw_key)
    player = User.objects.filter(link_key=key, role=User.Role.PLAYER, is_active=True).first()
    if player is None:
        raise PlayerKeyNotFoundError("Ключ не найден")
    link, created = GiftAdminLink.objects.get_or_create(admin=admin, player=player)
    if not created:
        raise ValueError("Этот игрок уже подключён")
    return link


def players_with_counts(admin) -> list[dict]:
    """Подключённые игроки + сколько подарков для каждого создал этот админ."""
    links = list(
        GiftAdminLink.objects.filter(admin=admin).select_related("player").order_by("created_at")
    )
    rows = (
        Gift.objects.filter(created_by=admin, user_id__in=[link.player_id for link in links])
        .values("user_id")
        .annotate(n=Count("id"))
    )
    counts = {row["user_id"]: row["n"] for row in rows}
    return [
        {
            "id": link.player_id,
            "username": link.player.username,
            "linked_at": link.created_at,
            "gifts_count": counts.get(link.player_id, 0),
        }
        for link in links
    ]
