"""Эндпоинты пользователя: сводка, профиль, виджеты, достижения, мини-игра, смена ключа."""

from django.conf import settings
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.generics import RetrieveAPIView
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.permissions import IsPlayer

from .achievements import UnknownAchievementError, achievements_state, claim_achievement
from .dashboard import build_dashboard
from .models import User
from .serializers import UserProfileReadSerializer, UserReadSerializer
from .services import CooldownError, claim_minigame_reward, regenerate_link_key


class _CurrentUserMixin:
    def get_object(self):
        return User.objects.select_related("profile").get(pk=self.request.user.pk)


@extend_schema(tags=["user"], description="Данные текущего пользователя (игрок или админ).")
class UserMeView(_CurrentUserMixin, RetrieveAPIView):
    serializer_class = UserReadSerializer


@extend_schema(tags=["user"], description="Профиль игрока с последними 50 спинами.")
class UserProfileView(_CurrentUserMixin, RetrieveAPIView):
    permission_classes = [IsPlayer]
    serializer_class = UserProfileReadSerializer


class DashboardView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(
        tags=["user"],
        responses=OpenApiTypes.OBJECT,
        description="Статистика, заявки, достижения и ближайший подарок для профиля.",
    )
    def get(self, request):
        return Response(build_dashboard(request.user, request))


class AchievementClaimView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(
        tags=["user"],
        request=None,
        responses=OpenApiTypes.OBJECT,
        description="Забрать награду за выполненное достижение (один раз).",
    )
    def post(self, request, code):
        try:
            balance = claim_achievement(request.user, code)
        except UnknownAchievementError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        state = next(a for a in achievements_state(request.user) if a["id"] == code)
        return Response({"balance": balance, "reward": state["reward"], "achievement": state})


class MiniGameRewardView(APIView):
    permission_classes = [IsPlayer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "minigame"

    @extend_schema(
        tags=["user"],
        request=None,
        responses=OpenApiTypes.OBJECT,
        description="Награда за мини-игру (с кулдауном).",
    )
    def post(self, request):
        try:
            profile = claim_minigame_reward(request.user)
        except CooldownError as exc:
            return Response(
                {"detail": str(exc), "retry_after": exc.retry_after},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        return Response(
            {"balance": profile.balance, "retry_after": settings.MINIGAME_COOLDOWN_SECONDS},
            status=status.HTTP_200_OK,
        )


class LinkKeyRegenerateView(APIView):
    permission_classes = [IsPlayer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "link"

    @extend_schema(
        tags=["user"],
        request=None,
        responses=OpenApiTypes.OBJECT,
        description="Выдать новый ключ привязки (подключённые админы остаются).",
    )
    def post(self, request):
        return Response({"link_key": regenerate_link_key(request.user)})
