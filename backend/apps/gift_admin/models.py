"""Привязка админа подарков к игроку (создаётся при вводе ключа игрока)."""

from django.db import models

from apps.core.base_models import BaseModel
from apps.users.models import User


class GiftAdminLink(BaseModel):
    admin = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="player_links",
        verbose_name="Админ подарков",
    )
    player = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="admin_links", verbose_name="Игрок"
    )

    class Meta:
        verbose_name = "Привязка админа к игроку"
        verbose_name_plural = "Привязки админов к игрокам"
        constraints = [
            models.UniqueConstraint(fields=["admin", "player"], name="uniq_admin_player_link")
        ]

    def __str__(self):
        return f"{self.admin.username} -> {self.player.username}"
