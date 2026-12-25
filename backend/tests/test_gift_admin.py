"""Панель админа подарков: привязка по ключу, создание/правка/удаление подарков."""

import io
import uuid

import pytest
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
from rest_framework.test import APIClient

from apps.gift_admin.models import GiftAdminLink
from apps.gifts.models import Gift, GiftPurchase
from apps.users.models import User

pytestmark = pytest.mark.django_db


def _gift_payload(**overrides):
    payload = {
        "name": "Cup",
        "description": "d",
        "price": settings.MIN_GIFT_PRICE,
        "required_spins": settings.MIN_GIFT_SPINS,
        "quantity": 2,
    }
    return {**payload, **overrides}


def _link(admin_api, player, key=None):
    return admin_api.post(
        reverse("gift_admin_players"), {"link_key": key or player.link_key}, format="json"
    )


def _gifts_url(player):
    return reverse("gift_admin_player_gifts", args=[player.id])


def _png():
    buf = io.BytesIO()
    Image.new("RGB", (2, 2), "pink").save(buf, "PNG")
    return SimpleUploadedFile("g.png", buf.getvalue(), content_type="image/png")


def _other_admin():
    other = User.objects.create_user(username="other", password="pass12345!", role="gift_admin")
    client = APIClient()
    client.force_authenticate(other)
    return other, client


def test_link_by_key_is_case_and_space_insensitive(gift_admin_api, user):
    resp = _link(gift_admin_api, user, f"  {user.link_key.lower()} ")
    assert resp.status_code == 201 and resp.data["username"] == "player"
    assert _link(gift_admin_api, user).status_code == 400  # повтор
    assert len(gift_admin_api.get(reverse("gift_admin_players")).data) == 1


def test_wrong_key_and_admin_key_not_found(gift_admin_api, gift_admin):
    assert _link(gift_admin_api, None, "HW-AAAA-BBBB").status_code == 404
    assert _link(gift_admin_api, None, "garbage").status_code == 404


def test_cannot_link_inactive_player(gift_admin_api, user):
    user.is_active = False
    user.save()
    assert _link(gift_admin_api, user).status_code == 404


def test_create_gift_shows_up_in_player_store(gift_admin_api, gift_admin, api, user):
    _link(gift_admin_api, user)
    resp = gift_admin_api.post(_gifts_url(user), _gift_payload(), format="json")
    assert resp.status_code == 201 and resp.data["is_active"] is True
    gift = Gift.objects.get(pk=resp.data["id"])
    assert gift.user == user and gift.created_by == gift_admin
    assert [g["name"] for g in api.get(reverse("gift_list")).data] == ["Cup"]
    assert gift_admin_api.get(reverse("gift_admin_players")).data[0]["gifts_count"] == 1


def test_create_gift_with_image_multipart_defaults_active(gift_admin_api, user, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    _link(gift_admin_api, user)
    payload = _gift_payload(name="Pic", quantity=1, image=_png())
    resp = gift_admin_api.post(_gifts_url(user), payload, format="multipart")
    assert resp.status_code == 201
    assert resp.data["is_active"] is True and "/media/gifts/" in resp.data["image_url"]


def test_create_gift_validation_and_unlinked_player(gift_admin_api, user):
    assert gift_admin_api.post(_gifts_url(user), _gift_payload(), format="json").status_code == 404
    _link(gift_admin_api, user)
    no_name = _gift_payload()
    del no_name["name"]
    assert gift_admin_api.post(_gifts_url(user), no_name, format="json").status_code == 400
    assert (
        gift_admin_api.post(_gifts_url(user), _gift_payload(price=-5), format="json").status_code
        == 400
    )


def test_gift_list_only_shows_own_gifts(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    other, _ = _other_admin()
    GiftAdminLink.objects.create(admin=other, player=user)
    Gift.objects.create(user=user, created_by=gift_admin, name="mine", quantity=1)
    Gift.objects.create(user=user, created_by=other, name="theirs", quantity=1)
    Gift.objects.create(user=user, name="from-django-admin", quantity=1)
    names = [g["name"] for g in gift_admin_api.get(_gifts_url(user)).data["gifts"]]
    assert names == ["mine"]


def test_patch_own_gift_only(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    other, other_api = _other_admin()
    GiftAdminLink.objects.create(admin=other, player=user)
    gift = Gift.objects.create(user=user, created_by=gift_admin, name="old", quantity=1)
    url = reverse("gift_admin_gift", args=[gift.id])
    resp = gift_admin_api.patch(
        url, {"name": "new", "price": settings.MIN_GIFT_PRICE + 50}, format="json"
    )
    assert resp.status_code == 200 and resp.data["name"] == "new" and resp.data["is_active"] is True
    assert other_api.patch(url, {"name": "hack"}, format="json").status_code == 404
    foreign = Gift.objects.create(user=user, name="django", quantity=1)
    foreign_url = reverse("gift_admin_gift", args=[foreign.id])
    assert gift_admin_api.patch(foreign_url, {"name": "x"}, format="json").status_code == 404


def test_patch_partial_can_deactivate(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    gift = Gift.objects.create(user=user, created_by=gift_admin, name="g", quantity=3)
    url = reverse("gift_admin_gift", args=[gift.id])
    assert gift_admin_api.patch(url, {"is_active": False}, format="json").data["is_active"] is False


def test_delete_gift_rules(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    free = Gift.objects.create(user=user, created_by=gift_admin, name="free", quantity=1)
    bought = Gift.objects.create(user=user, created_by=gift_admin, name="bought", quantity=1)
    GiftPurchase.objects.create(user=user, gift=bought, payment_type="currency")
    assert gift_admin_api.delete(reverse("gift_admin_gift", args=[free.id])).status_code == 204
    assert gift_admin_api.delete(reverse("gift_admin_gift", args=[bought.id])).status_code == 400
    assert (
        Gift.objects.filter(pk=bought.pk).exists() and not Gift.objects.filter(pk=free.pk).exists()
    )
    assert gift_admin_api.delete(reverse("gift_admin_gift", args=[uuid.uuid4()])).status_code == 404


def test_admin_unlinks_player_and_loses_access(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    gift = Gift.objects.create(user=user, created_by=gift_admin, name="g", quantity=1)
    assert gift_admin_api.delete(reverse("gift_admin_player", args=[user.id])).status_code == 204
    assert gift_admin_api.delete(reverse("gift_admin_player", args=[user.id])).status_code == 404
    assert gift_admin_api.get(_gifts_url(user)).status_code == 404
    url = reverse("gift_admin_gift", args=[gift.id])
    assert gift_admin_api.patch(url, {"name": "x"}, format="json").status_code == 404
    assert Gift.objects.filter(pk=gift.pk).exists()  # подарок остаётся у игрока


def test_player_sees_and_unlinks_admins(gift_admin_api, gift_admin, api, user):
    _link(gift_admin_api, user)
    admins = api.get(reverse("my_admins")).data
    assert [a["admin_username"] for a in admins] == ["giver"]
    assert api.delete(reverse("my_admin_detail", args=[admins[0]["id"]])).status_code == 204
    assert api.get(reverse("my_admins")).data == []
    assert gift_admin_api.get(_gifts_url(user)).status_code == 404


def test_regenerating_key_keeps_existing_links(gift_admin_api, api, user):
    _link(gift_admin_api, user)
    old_key = user.link_key
    api.post(reverse("link_key_regenerate"))
    assert len(gift_admin_api.get(reverse("gift_admin_players")).data) == 1
    _, other_api = _other_admin()
    assert _link(other_api, user, old_key).status_code == 404  # старый ключ не работает


def test_link_model_admin_changelist(client):
    root = User.objects.create_superuser(username="root", password="pass12345!")
    client.force_login(root)
    assert client.get(reverse("admin:gift_admin_giftadminlink_changelist")).status_code == 200
