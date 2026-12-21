"""Эндпоинты подарков текущего игрока."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsPlayer

from .models import Gift
from .serializers import GiftBuyRequestSerializer, GiftReadSerializer
from .services import purchase_gift


class GiftListView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(responses=GiftReadSerializer(many=True), tags=["gifts"])
    def get(self, request):
        gifts = Gift.objects.filter(user=request.user).order_by("created_at")
        return Response(GiftReadSerializer(gifts, many=True, context={"request": request}).data)


class GiftBuyView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(request=GiftBuyRequestSerializer, responses=OpenApiTypes.OBJECT, tags=["gifts"])
    def post(self, request, gift_id):
        serializer = GiftBuyRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = purchase_gift(request.user, gift_id, serializer.validated_data["payment_type"])
        except Gift.DoesNotExist:
            return Response({"detail": "Подарок не найден"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {
                "detail": "Покупка успешна",
                "balance": result["balance"],
                "total_spins": result["total_spins"],
            }
        )
