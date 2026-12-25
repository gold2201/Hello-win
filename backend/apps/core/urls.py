"""Маршруты /api/public/."""

from django.urls import path

from .views import PublicStatsView

urlpatterns = [
    path("stats/", PublicStatsView.as_view(), name="public_stats"),
]
