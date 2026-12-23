"""Эндпоинты слота (только для игроков): состояние (с таблицей выплат) и вращение."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.permissions import IsPlayer

from .models import SlotSpin
from .serializers import (
    SlotStateReadSerializer,
    SpinRequestSerializer,
    SpinResponseSerializer,
)
from .services import BET_OPTIONS, paytable, process_spin

TOP_WINS_LIMIT = 5


class SlotStateView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(responses=SlotStateReadSerializer, tags=["slot"])
    def get(self, request):
        profile = request.user.profile
        top_wins = SlotSpin.objects.filter(user=request.user, win_amount__gt=0).order_by(
            "-win_amount"
        )[:TOP_WINS_LIMIT]
        data = {
            "username": request.user.username,
            "balance": profile.balance,
            "total_spins": profile.total_spins,
            "bet_options": BET_OPTIONS,
            "paytable": paytable(),
            "top_wins": top_wins,
        }
        return Response(SlotStateReadSerializer(data).data)


class SpinView(APIView):
    permission_classes = [IsPlayer]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "spin"

    @extend_schema(request=SpinRequestSerializer, responses=SpinResponseSerializer, tags=["slot"])
    def post(self, request):
        serializer = SpinRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = process_spin(request.user, serializer.validated_data["bet"])
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(SpinResponseSerializer(result).data, status=status.HTTP_200_OK)
