"""Пользователь (игрок или админ подарков), игровой профиль и полученные достижения."""

from django.contrib.auth.base_user import AbstractBaseUser
from django.contrib.auth.models import PermissionsMixin
from django.db import models

from apps.core.base_models import BaseModel

from .keys import generate_unique_link_key
from .managers import UserManager


class User(AbstractBaseUser, PermissionsMixin, BaseModel):
    class Role(models.TextChoices):
        PLAYER = "player", "Игрок"
        GIFT_ADMIN = "gift_admin", "Админ подарков"

    username = models.CharField(max_length=150, unique=True, verbose_name="Никнейм")
    role = models.CharField(
        max_length=20, choices=Role.choices, default=Role.PLAYER, verbose_name="Роль"
    )
    link_key = models.CharField(
        max_length=20,
        unique=True,
        null=True,
        blank=True,
        editable=False,
        verbose_name="Ключ привязки",
    )
    is_active = models.BooleanField(default=True, verbose_name="Активен")
    is_staff = models.BooleanField(
        default=False,
        verbose_name="Статус персонала",
        help_text="Определяет, может ли пользователь войти в админку.",
    )

    objects = UserManager()

    USERNAME_FIELD = "username"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.username

    def save(self, *args, **kwargs):
        if self.role == self.Role.PLAYER and not self.link_key:
            self.link_key = generate_unique_link_key()
        super().save(*args, **kwargs)


class PlayerProfile(BaseModel):
    user = models.OneToOneField(
        User, on_delete=models.CASCADE, related_name="profile", verbose_name="Пользователь"
    )
    balance = models.PositiveIntegerField(default=0, verbose_name="Баланс (монеты)")
    total_spins = models.PositiveIntegerField(default=0, verbose_name="Всего спинов")
    last_minigame_reward_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Последняя награда мини-игры"
    )

    class Meta:
        verbose_name = "Профиль игрока"
        verbose_name_plural = "Профили игроков"

    def __str__(self):
        return f"Профиль {self.user.username}"


class UserAchievement(BaseModel):
    """Полученное (забранное) достижение; created_at — когда игрок забрал награду."""

    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="achievements", verbose_name="Игрок"
    )
    code = models.CharField(max_length=50, verbose_name="Код достижения")
    reward = models.PositiveIntegerField(default=0, verbose_name="Награда (монеты)")

    class Meta:
        verbose_name = "Достижение игрока"
        verbose_name_plural = "Достижения игроков"
        constraints = [
            models.UniqueConstraint(fields=["user", "code"], name="uniq_user_achievement")
        ]

    def __str__(self):
        return f"{self.user.username}: {self.code}"
