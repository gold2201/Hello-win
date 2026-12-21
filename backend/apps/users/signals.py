"""Создание игрового профиля при регистрации игрока (у админа подарков профиля нет)."""

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import PlayerProfile, User


@receiver(post_save, sender=User)
def create_player_profile(sender, instance, created, **kwargs):
    if created and instance.role == User.Role.PLAYER:
        PlayerProfile.objects.create(user=instance, balance=settings.STARTING_BALANCE)
