"""Сериализаторы пользователя и профиля."""

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.slot.models import SlotSpin

from .models import User
from .services import minigame_retry_after

HISTORY_LIMIT = 50
USER_FIELDS: tuple[str, ...] = (
    "id",
    "username",
    "role",
    "link_key",
    "balance",
    "total_spins",
    "minigame_retry_after",
)


class UserReadSerializer(serializers.ModelSerializer):
    balance = serializers.IntegerField(source="profile.balance", read_only=True)
    total_spins = serializers.IntegerField(source="profile.total_spins", read_only=True)
    minigame_retry_after = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = USER_FIELDS

    def get_minigame_retry_after(self, obj) -> int:
        profile = getattr(obj, "profile", None)  # у админа подарков профиля нет
        return minigame_retry_after(profile) if profile else 0


class SlotSpinReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = SlotSpin
        fields = ("id", "bet", "win_amount", "created_at")


class UserProfileReadSerializer(UserReadSerializer):
    spin_history = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = (*USER_FIELDS, "spin_history")

    @extend_schema_field(SlotSpinReadSerializer(many=True))
    def get_spin_history(self, obj):
        spins = obj.slot_spins.order_by("-created_at")[:HISTORY_LIMIT]
        return SlotSpinReadSerializer(spins, many=True).data
