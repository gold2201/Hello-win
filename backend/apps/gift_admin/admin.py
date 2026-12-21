"""Админка привязок админов подарков к игрокам."""

from django.contrib import admin

from .models import GiftAdminLink


@admin.register(GiftAdminLink)
class GiftAdminLinkAdmin(admin.ModelAdmin):
    list_display = ("admin", "player", "created_at")
    list_select_related = ("admin", "player")
    search_fields = ("admin__username", "player__username")
    readonly_fields = ("created_at", "updated_at")
