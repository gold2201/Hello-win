"""Права доступа по роли пользователя: игрок / админ подарков."""

from rest_framework.permissions import BasePermission

from apps.users.models import User


class _RoleRequired(BasePermission):
    role: str = ""
    message = "Недоступно для вашей роли"

    def has_permission(self, request, view):
        user = request.user
        return bool(user and user.is_authenticated and getattr(user, "role", None) == self.role)


class IsPlayer(_RoleRequired):
    role = User.Role.PLAYER


class IsGiftAdmin(_RoleRequired):
    role = User.Role.GIFT_ADMIN
