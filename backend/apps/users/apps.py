"""Конфигурация приложения users (подключает сигналы)."""

from django.apps import AppConfig


class UsersConfig(AppConfig):
    name = "apps.users"
    verbose_name = "Пользователи"

    def ready(self):
        from . import signals  # noqa: F401
