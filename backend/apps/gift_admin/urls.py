"""Маршруты /api/gift-admin/."""

from django.urls import path

from .views import (
    GiftDetailView,
    LinkedPlayerDetailView,
    LinkedPlayersView,
    MyAdminDetailView,
    MyAdminsView,
    PlayerGiftsView,
)

urlpatterns = [
    path("players/", LinkedPlayersView.as_view(), name="gift_admin_players"),
    path("players/<uuid:player_id>/", LinkedPlayerDetailView.as_view(), name="gift_admin_player"),
    path(
        "players/<uuid:player_id>/gifts/",
        PlayerGiftsView.as_view(),
        name="gift_admin_player_gifts",
    ),
    path("gifts/<uuid:gift_id>/", GiftDetailView.as_view(), name="gift_admin_gift"),
    path("my-admins/", MyAdminsView.as_view(), name="my_admins"),
    path("my-admins/<uuid:link_id>/", MyAdminDetailView.as_view(), name="my_admin_detail"),
]
