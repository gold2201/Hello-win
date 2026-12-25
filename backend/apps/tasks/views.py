"""Эндпоинты заданий: для игрока и для администратора системы (Django staff)."""

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.permissions import IsPlayer

from .models import Task, TaskRequest
from .serializers import (
    TaskReadSerializer,
    TaskRequestActionSerializer,
    TaskRequestCreateSerializer,
    TaskRequestReadSerializer,
)
from .services import available_tasks, process_task_request, submit_task_request

_REQUESTS = TaskRequest.objects.select_related("user", "task")


class TaskListView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(responses=TaskReadSerializer(many=True), tags=["tasks"])
    def get(self, request):
        tasks = available_tasks(request.user).order_by("reward")
        return Response(TaskReadSerializer(tasks, many=True).data)


class UserTaskRequestListView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(responses=TaskRequestReadSerializer(many=True), tags=["tasks"])
    def get(self, request):
        queryset = _REQUESTS.filter(user=request.user).order_by("-created_at")
        return Response(TaskRequestReadSerializer(queryset, many=True).data)


class TaskRequestCreateView(APIView):
    permission_classes = [IsPlayer]

    @extend_schema(
        request=TaskRequestCreateSerializer, responses=TaskRequestReadSerializer, tags=["tasks"]
    )
    def post(self, request):
        serializer = TaskRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            task_request = submit_task_request(request.user, serializer.validated_data["task_id"])
        except Task.DoesNotExist:
            return Response({"detail": "Задание не найдено"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            TaskRequestReadSerializer(task_request).data, status=status.HTTP_201_CREATED
        )


class AdminTaskRequestListView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(responses=TaskRequestReadSerializer(many=True), tags=["tasks"])
    def get(self, request):
        queryset = _REQUESTS.order_by("-created_at")
        status_filter = request.query_params.get("status")
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return Response(TaskRequestReadSerializer(queryset, many=True).data)


class AdminTaskRequestProcessView(APIView):
    permission_classes = [IsAdminUser]

    @extend_schema(
        request=TaskRequestActionSerializer, responses=TaskRequestReadSerializer, tags=["tasks"]
    )
    def post(self, request, request_id):
        serializer = TaskRequestActionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            task_request = process_task_request(
                request_id, request.user, serializer.validated_data["action"]
            )
        except TaskRequest.DoesNotExist:
            return Response({"detail": "Запрос не найден"}, status=status.HTTP_404_NOT_FOUND)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(TaskRequestReadSerializer(task_request).data)
