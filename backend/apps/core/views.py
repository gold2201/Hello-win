"""Публичные эндпоинты (без авторизации)."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .stats import public_stats


class PublicStatsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list = []  # токен не нужен и не проверяется
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "public"

    @extend_schema(
        responses=OpenApiTypes.OBJECT,
        tags=["public"],
        description="Счётчики и крупные выигрыши за сутки для главной (имена частично скрыты).",
    )
    def get(self, request):
        return Response(public_stats())
