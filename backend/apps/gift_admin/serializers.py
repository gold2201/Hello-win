"""Сериализаторы панели админа подарков."""

from rest_framework import serializers

from apps.gifts.models import Gift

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
