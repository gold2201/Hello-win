"""Маршруты /api/user/."""

from django.urls import path

from .views import LinkKeyRegenerateView, MiniGameRewardView, UserMeView, UserProfileView

urlpatterns = [
    path("me/", UserMeView.as_view(), name="user_me"),
    path("profile/", UserProfileView.as_view(), name="user_profile"),
    path("minigame-reward/", MiniGameRewardView.as_view(), name="minigame_reward"),
    path("link-key/", LinkKeyRegenerateView.as_view(), name="link_key_regenerate"),
]
