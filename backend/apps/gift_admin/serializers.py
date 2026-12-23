"""Сериализаторы панели админа подарков (с проверкой экономических минимумов)."""

from django.conf import settings
from rest_framework import serializers

from apps.gifts.models import Gift
from apps.tasks.models import Task, TaskRequest

MAX_IMAGE_BYTES = 5 * 1024 * 1024


class LinkKeySerializer(serializers.Serializer):
    link_key = serializers.CharField(max_length=40)


class LinkedPlayerSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    username = serializers.CharField()
    linked_at = serializers.DateTimeField()
    gifts_count = serializers.IntegerField()


class MyAdminSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    admin_username = serializers.CharField()
    linked_at = serializers.DateTimeField()


class EconomySerializer(serializers.Serializer):
    spin_cost = serializers.IntegerField()
    min_task_reward = serializers.IntegerField()
    min_gift_price = serializers.IntegerField()
    min_gift_spins = serializers.IntegerField()
    max_gift_spins = serializers.IntegerField()


class AdminGiftSerializer(serializers.ModelSerializer):
    # default=True нужен, чтобы отсутствующее поле в multipart не превращалось в False
    is_active = serializers.BooleanField(default=True)
    image = serializers.ImageField(write_only=True, required=False)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Gift
        fields = (
            "id",
            "name",
            "description",
            "price",
            "required_spins",
            "quantity",
            "is_active",
            "image",
            "image_url",
            "created_at",
        )
        read_only_fields = ("id", "created_at")

    def get_image_url(self, obj) -> str | None:
        if not obj.image:
            return None
        request = self.context.get("request")
        return request.build_absolute_uri(obj.image.url) if request else obj.image.url

    def validate_image(self, value):
        if value.size > MAX_IMAGE_BYTES:
            raise serializers.ValidationError("Файл больше 5 МБ")
        return value

    def validate_price(self, value):
        minimum = settings.MIN_GIFT_PRICE
        if value < minimum:
            raise serializers.ValidationError(f"Цена подарка — не меньше {minimum} монет")
        return value

    def validate_required_spins(self, value):
        low, high = settings.MIN_GIFT_SPINS, settings.MAX_GIFT_SPINS
        if not low <= value <= high:
            raise serializers.ValidationError(f"Спинов для подарка нужно от {low} до {high}")
        return value

    def validate(self, attrs):
        if self.instance is None:  # при создании цена и спины обязательны (иначе сработал бы 0)
            missing = {
                key: "Обязательное поле" for key in ("price", "required_spins") if key not in attrs
            }
            if missing:
                raise serializers.ValidationError(missing)
        return attrs


class AdminTaskSerializer(serializers.ModelSerializer):
    is_active = serializers.BooleanField(default=True)

    class Meta:
        model = Task
        fields = ("id", "title", "description", "reward", "is_active", "created_at")
        read_only_fields = ("id", "created_at")

    def validate_reward(self, value):
        minimum = settings.MIN_TASK_REWARD
        if value < minimum:
            raise serializers.ValidationError(f"Награда за задание — не меньше {minimum} монет")
        return value

    def validate(self, attrs):
        if self.instance is None and "reward" not in attrs:
            raise serializers.ValidationError({"reward": "Обязательное поле"})
        return attrs


class AdminTaskRequestSerializer(serializers.ModelSerializer):
    player = serializers.CharField(source="user.username", read_only=True)
    task_title = serializers.CharField(source="task.title", read_only=True)
    task_reward = serializers.IntegerField(source="task.reward", read_only=True)

    class Meta:
        model = TaskRequest
        fields = (
            "id",
            "player",
            "task",
            "task_title",
            "task_reward",
            "status",
            "created_at",
            "processed_at",
        )


class TaskRequestActionSerializer(serializers.Serializer):
    action = serializers.ChoiceField(choices=["approve", "reject"])
