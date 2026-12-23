"""Экономические ограничения: границы цен, наград и спинов для подарков/заданий."""

import pytest
from django.conf import settings
from django.urls import reverse

from apps.core.economy import economy_limits
from apps.gifts.models import Gift

pytestmark = pytest.mark.django_db


def _link(admin_api, player):
    admin_api.post(reverse("gift_admin_players"), {"link_key": player.link_key}, format="json")
    return reverse("gift_admin_player_gifts", args=[player.id])


def _payload(**overrides):
    base = {
        "name": "G",
        "price": settings.MIN_GIFT_PRICE,
        "required_spins": settings.MIN_GIFT_SPINS,
        "quantity": 1,
    }
    return {**base, **overrides}


def test_limits_are_consistent_with_economy():
    limits = economy_limits()
    assert limits["min_gift_price"] > settings.STARTING_BALANCE  # новичок не купит сразу
    assert limits["min_gift_spins"] <= limits["max_gift_spins"]
    assert limits["min_task_reward"] >= limits["spin_cost"]
    assert limits["min_gift_spins"] * limits["spin_cost"] <= settings.STARTING_BALANCE


def test_economy_endpoint_for_admin_only(gift_admin_api, api):
    assert gift_admin_api.get(reverse("gift_admin_economy")).data == economy_limits()
    assert api.get(reverse("gift_admin_economy")).status_code == 403


def test_gift_price_below_minimum_rejected(gift_admin_api, user):
    url = _link(gift_admin_api, user)
    resp = gift_admin_api.post(url, _payload(price=settings.MIN_GIFT_PRICE - 1), format="json")
    assert resp.status_code == 400 and "price" in resp.data
    assert gift_admin_api.post(url, _payload(), format="json").status_code == 201  # граница ОК


@pytest.mark.parametrize("offset", [-1, 1])
def test_gift_spins_outside_range_rejected(gift_admin_api, user, offset):
    url = _link(gift_admin_api, user)
    too_low = _payload(required_spins=settings.MIN_GIFT_SPINS - 1)
    too_high = _payload(required_spins=settings.MAX_GIFT_SPINS + 1)
    resp = gift_admin_api.post(url, too_low if offset < 0 else too_high, format="json")
    assert resp.status_code == 400 and "required_spins" in resp.data


def test_gift_spins_boundaries_accepted(gift_admin_api, user):
    url = _link(gift_admin_api, user)
    for spins in (settings.MIN_GIFT_SPINS, settings.MAX_GIFT_SPINS):
        assert (
            gift_admin_api.post(url, _payload(required_spins=spins), format="json").status_code
            == 201
        )


def test_gift_price_and_spins_required_on_create(gift_admin_api, user):
    url = _link(gift_admin_api, user)
    resp = gift_admin_api.post(url, {"name": "G", "quantity": 1}, format="json")
    assert resp.status_code == 400 and {"price", "required_spins"} <= resp.data.keys()


def test_patch_validates_only_changed_fields(gift_admin_api, gift_admin, user):
    _link(gift_admin_api, user)
    legacy = Gift.objects.create(user=user, created_by=gift_admin, name="old", price=0, quantity=1)
    url = reverse("gift_admin_gift", args=[legacy.id])
    assert gift_admin_api.patch(url, {"name": "renamed"}, format="json").status_code == 200
    assert gift_admin_api.patch(url, {"price": 10}, format="json").status_code == 400
    assert gift_admin_api.patch(url, {"required_spins": 1000}, format="json").status_code == 400
