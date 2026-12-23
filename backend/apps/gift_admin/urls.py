"""Маршруты /api/gift-admin/."""

from django.urls import path

from .views import (
    EconomyView,
    GiftDetailView,
    LinkedPlayerDetailView,
    LinkedPlayersView,
    MyAdminDetailView,
    MyAdminsView,
    PlayerGiftsView,
    PlayerTasksView,
    TaskDetailView,
    TaskRequestProcessView,
    TaskRequestsView,
)

urlpatterns = [
    path("economy/", EconomyView.as_view(), name="gift_admin_economy"),
    path("players/", LinkedPlayersView.as_view(), name="gift_admin_players"),
    path("players/<uuid:player_id>/", LinkedPlayerDetailView.as_view(), name="gift_admin_player"),
    path(
        "players/<uuid:player_id>/gifts/",
        PlayerGiftsView.as_view(),
        name="gift_admin_player_gifts",
    ),
    path(
        "players/<uuid:player_id>/tasks/",
        PlayerTasksView.as_view(),
        name="gift_admin_player_tasks",
    ),
    path("gifts/<uuid:gift_id>/", GiftDetailView.as_view(), name="gift_admin_gift"),
    path("tasks/<uuid:task_id>/", TaskDetailView.as_view(), name="gift_admin_task"),
    path("task-requests/", TaskRequestsView.as_view(), name="gift_admin_task_requests"),
    path(
        "task-requests/<uuid:request_id>/process/",
        TaskRequestProcessView.as_view(),
        name="gift_admin_task_request_process",
    ),
    path("my-admins/", MyAdminsView.as_view(), name="my_admins"),
    path("my-admins/<uuid:link_id>/", MyAdminDetailView.as_view(), name="my_admin_detail"),
]
