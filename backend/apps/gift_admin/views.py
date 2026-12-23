"""Эндпоинты админа подарков (ключи, подарки, задания, заявки) и список админов у игрока."""

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.economy import economy_limits
from apps.core.permissions import IsGiftAdmin, IsPlayer
from apps.gifts.models import Gift
from apps.tasks.models import Task, TaskRequest
from apps.tasks.services import process_task_request

from .models import GiftAdminLink
from .serializers import (
    AdminGiftSerializer,
    AdminTaskRequestSerializer,
    AdminTaskSerializer,
    EconomySerializer,
    LinkedPlayerSerializer,
    LinkKeySerializer,
    MyAdminSerializer,
    TaskRequestActionSerializer,
)
from .services import PlayerKeyNotFoundError, link_player, players_with_counts

NOT_LINKED = {"detail": "Игрок не найден среди ваших подключений"}
REQUESTS_LIMIT = 200


def _linked_player(admin, player_id):
    link = (
        GiftAdminLink.objects.select_related("player")
        .filter(admin=admin, player_id=player_id)
        .first()
    )
    return link.player if link else None


def _admin_requests(admin):
    """Заявки на задания этого админа от игроков, которые всё ещё к нему подключены."""
    return TaskRequest.objects.filter(
        task__created_by=admin, task__user__admin_links__admin=admin
    ).select_related("user", "task")


class EconomyView(APIView):
    permission_classes = [IsGiftAdmin]

    @extend_schema(responses=EconomySerializer, tags=["gift-admin"])
    def get(self, request):
        return Response(EconomySerializer(economy_limits()).data)


class LinkedPlayersView(APIView):
    permission_classes = [IsGiftAdmin]
    throttle_scope = "link"

    def get_throttles(self):
        # ограничиваем только ввод ключей (защита от перебора)
        return [ScopedRateThrottle()] if self.request.method == "POST" else []

    @extend_schema(responses=LinkedPlayerSerializer(many=True), tags=["gift-admin"])
    def get(self, request):
        return Response(LinkedPlayerSerializer(players_with_counts(request.user), many=True).data)

    @extend_schema(request=LinkKeySerializer, responses=LinkedPlayerSerializer, tags=["gift-admin"])
    def post(self, request):
        serializer = LinkKeySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            link = link_player(request.user, serializer.validated_data["link_key"])
        except PlayerKeyNotFoundError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        item = {
            "id": link.player_id,
            "username": link.player.username,
            "linked_at": link.created_at,
            "gifts_count": 0,
        }
        return Response(LinkedPlayerSerializer(item).data, status=status.HTTP_201_CREATED)


class LinkedPlayerDetailView(APIView):
    permission_classes = [IsGiftAdmin]

    @extend_schema(responses={204: None}, tags=["gift-admin"])
    def delete(self, request, player_id):
        deleted, _ = GiftAdminLink.objects.filter(admin=request.user, player_id=player_id).delete()
        if not deleted:
            return Response(NOT_LINKED, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


class PlayerGiftsView(APIView):
    permission_classes = [IsGiftAdmin]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @extend_schema(responses=OpenApiTypes.OBJECT, tags=["gift-admin"])
    def get(self, request, player_id):
        player = _linked_player(request.user, player_id)
        if player is None:
            return Response(NOT_LINKED, status=status.HTTP_404_NOT_FOUND)
        gifts = Gift.objects.filter(user=player, created_by=request.user).order_by("-created_at")
        return Response(
            {
                "player": {"id": player.id, "username": player.username},
                "gifts": AdminGiftSerializer(gifts, many=True, context={"request": request}).data,
            }
        )

    @extend_schema(request=AdminGiftSerializer, responses=AdminGiftSerializer, tags=["gift-admin"])
    def post(self, request, player_id):
        player = _linked_player(request.user, player_id)
        if player is None:
            return Response(NOT_LINKED, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminGiftSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save(user=player, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class GiftDetailView(APIView):
    """Правка и удаление — только своих подарков и только пока игрок подключён."""

    permission_classes = [IsGiftAdmin]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    @staticmethod
    def _gift(request, gift_id):
        return Gift.objects.filter(
            pk=gift_id, created_by=request.user, user__admin_links__admin=request.user
        ).first()

    @extend_schema(request=AdminGiftSerializer, responses=AdminGiftSerializer, tags=["gift-admin"])
    def patch(self, request, gift_id):
        gift = self._gift(request, gift_id)
        if gift is None:
            return Response({"detail": "Подарок не найден"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminGiftSerializer(
            gift, data=request.data, partial=True, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @extend_schema(responses={204: None}, tags=["gift-admin"])
    def delete(self, request, gift_id):
        gift = self._gift(request, gift_id)
        if gift is None:
            return Response({"detail": "Подарок не найден"}, status=status.HTTP_404_NOT_FOUND)
        if gift.purchases.exists():
            return Response(
                {
                    "detail": "Подарок уже куплен — его нельзя удалить, скройте его (выключите «активен»)"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        gift.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PlayerTasksView(APIView):
    permission_classes = [IsGiftAdmin]

    @extend_schema(responses=OpenApiTypes.OBJECT, tags=["gift-admin"])
    def get(self, request, player_id):
        player = _linked_player(request.user, player_id)
        if player is None:
            return Response(NOT_LINKED, status=status.HTTP_404_NOT_FOUND)
        tasks = Task.objects.filter(user=player, created_by=request.user).order_by("-created_at")
        return Response(
            {
                "player": {"id": player.id, "username": player.username},
                "tasks": AdminTaskSerializer(tasks, many=True).data,
            }
        )

    @extend_schema(request=AdminTaskSerializer, responses=AdminTaskSerializer, tags=["gift-admin"])
    def post(self, request, player_id):
        player = _linked_player(request.user, player_id)
        if player is None:
            return Response(NOT_LINKED, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminTaskSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(user=player, created_by=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class TaskDetailView(APIView):
    """Правка и удаление — только своих заданий и только пока игрок подключён."""

    permission_classes = [IsGiftAdmin]

    @staticmethod
    def _task(request, task_id):
        return Task.objects.filter(
            pk=task_id, created_by=request.user, user__admin_links__admin=request.user
        ).first()

    @extend_schema(request=AdminTaskSerializer, responses=AdminTaskSerializer, tags=["gift-admin"])
    def patch(self, request, task_id):
        task = self._task(request, task_id)
        if task is None:
            return Response({"detail": "Задание не найдено"}, status=status.HTTP_404_NOT_FOUND)
        serializer = AdminTaskSerializer(task, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data)

    @extend_schema(responses={204: None}, tags=["gift-admin"])
    def delete(self, request, task_id):
        task = self._task(request, task_id)
        if task is None:
            return Response({"detail": "Задание не найдено"}, status=status.HTTP_404_NOT_FOUND)
        if task.requests.exists():
            return Response(
                {
                    "detail": "По заданию уже есть заявки — его нельзя удалить, скройте его (выключите «активно»)"
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        task.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class TaskRequestsView(APIView):
    permission_classes = [IsGiftAdmin]

    @extend_schema(
        responses=AdminTaskRequestSerializer(many=True),
        parameters=[OpenApiParameter("status", str, required=False)],
        tags=["gift-admin"],
    )
    def get(self, request):
        queryset = _admin_requests(request.user).order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return Response(AdminTaskRequestSerializer(queryset[:REQUESTS_LIMIT], many=True).data)


class TaskRequestProcessView(APIView):
    """Админ решает: начислить награду (approve) или отклонить (reject)."""

    permission_classes = [IsGiftAdmin]

    @extend_schema(
        request=TaskRequestActionSerializer,
        responses=AdminTaskRequestSerializer,
        tags=["gift-admin"],
    )
    def post(self, request, request_id):
        serializer = TaskRequestActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        task_request = _admin_requests(request.user).filter(pk=request_id).first()
        if task_request is None:
            return Response({"detail": "Заявка не найдена"}, status=status.HTTP_404_NOT_FOUND)
        try:
            result = process_task_request(
                task_request.pk, request.user, serializer.validated_data["action"]
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(AdminTaskRequestSerializer(result).data)


class MyAdminsView(APIView):
    """Для игрока: какие админы подарков к нему подключены."""

    permission_classes = [IsPlayer]

    @extend_schema(responses=MyAdminSerializer(many=True), tags=["gift-admin"])
    def get(self, request):
        links = (
            GiftAdminLink.objects.filter(player=request.user)
            .select_related("admin")
            .order_by("created_at")
        )
        items = [
            {"id": link.id, "admin_username": link.admin.username, "linked_at": link.created_at}
            for link in links
        ]
        return Response(MyAdminSerializer(items, many=True).data)


class MyAdminDetailView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(responses={204: None}, tags=["gift-admin"])
    def delete(self, request, link_id):
        deleted, _ = GiftAdminLink.objects.filter(pk=link_id, player=request.user).delete()
        if not deleted:
            return Response({"detail": "Подключение не найдено"}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)
