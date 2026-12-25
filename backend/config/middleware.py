"""JWT-аутентификация для WebSocket (токен передаётся в query-параметре ?token=)."""

from urllib.parse import parse_qs

from channels.db import database_sync_to_async
from channels.middleware import BaseMiddleware
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import AccessToken


@database_sync_to_async
def get_user_from_token(raw_token: str):
    """Проверяет подпись, срок и тип токена; возвращает активного пользователя или Anonymous."""
    try:
        user_id = AccessToken(raw_token)["user_id"]  # type: ignore[arg-type]
        user = get_user_model().objects.get(pk=user_id)
    except (TokenError, KeyError, get_user_model().DoesNotExist):
        return AnonymousUser()
    return user if user.is_active else AnonymousUser()


class JwtAuthMiddleware(BaseMiddleware):
    async def __call__(self, scope, receive, send):
        params = parse_qs(scope.get("query_string", b"").decode())
        token = params.get("token", [None])[0]
        scope["user"] = await get_user_from_token(token) if token else AnonymousUser()
        return await super().__call__(scope, receive, send)
