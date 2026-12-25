"""Админка слота."""

from django.contrib import admin

from .models import SlotSpin


@admin.register(SlotSpin)
class SlotSpinAdmin(admin.ModelAdmin):
    list_display = ("user", "bet", "win_amount", "created_at")
    list_select_related = ("user",)
    search_fields = ("user__username",)
    readonly_fields = ("user", "bet", "win_amount", "created_at", "updated_at")
