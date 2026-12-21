"""Админка подарков."""

from django.contrib import admin

from .models import Gift, GiftPurchase


@admin.register(Gift)
class GiftAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "user",
        "price",
        "required_spins",
        "quantity",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active", "user")
    list_select_related = ("user",)
    search_fields = ("name", "description", "user__username")
    list_editable = (
        "price",
        "required_spins",
        "quantity",
        "is_active",
    )
    readonly_fields = ("created_at", "updated_at")
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "user",
                    "name",
                    "description",
                    "image",
                    "price",
                    "required_spins",
                    "quantity",
                    "is_active",
                )
            },
        ),
        (
            "Даты",
            {
                "fields": ("created_at", "updated_at"),
                "classes": ("collapse",),
            },
        ),
    )


@admin.register(GiftPurchase)
class GiftPurchaseAdmin(admin.ModelAdmin):
    list_display = ("user", "gift", "payment_type", "created_at")
    list_filter = ("payment_type", "created_at")
    search_fields = ("user__username", "gift__name")
    list_select_related = ("user", "gift")
    readonly_fields = ("created_at", "updated_at")
