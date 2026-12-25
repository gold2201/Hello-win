"""Сериализаторы слота."""

from rest_framework import serializers

from apps.users.serializers import SlotSpinReadSerializer

from .services import BET_OPTIONS


class SlotStateReadSerializer(serializers.Serializer):
    username = serializers.CharField()
    balance = serializers.IntegerField()
    total_spins = serializers.IntegerField()
    bet_options = serializers.ListField(child=serializers.IntegerField())
    paytable = serializers.ListField(child=serializers.DictField())
    top_wins = SlotSpinReadSerializer(many=True)


class SpinRequestSerializer(serializers.Serializer):
    bet = serializers.ChoiceField(choices=BET_OPTIONS)


class SpinResponseSerializer(serializers.Serializer):
    matrix = serializers.ListField(child=serializers.ListField(child=serializers.CharField()))
    win_amount = serializers.IntegerField()
    total_win_multiplier = serializers.DecimalField(max_digits=6, decimal_places=2)
    balance = serializers.IntegerField()
    total_spins = serializers.IntegerField()
    combinations = serializers.ListField(child=serializers.DictField())
