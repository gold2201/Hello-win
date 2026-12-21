"""Ключи привязки игрока к админам подарков (формат HW-XXXX-XXXX, без похожих символов)."""

import secrets

ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ"


def random_link_key() -> str:
    def part() -> str:
        return "".join(secrets.choice(ALPHABET) for _ in range(4))

    return f"HW-{part()}-{part()}"


def normalize_link_key(raw: str) -> str:
    return "".join(raw.split()).upper()


def generate_unique_link_key() -> str:
    from django.apps import apps

    user_model = apps.get_model("users", "User")
    while True:
        key = random_link_key()
        if not user_model.objects.filter(link_key=key).exists():
            return key
