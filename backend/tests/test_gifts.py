"""Подарки: список, оплата монетами/спинами, ограничения."""

import pytest
from django.urls import reverse

from apps.gifts.models import Gift, GiftPurchase

pytestmark = pytest.mark.django_db


def _buy(api, gift, payment_type):
    return api.post(
        reverse("gift_buy", args=[gift.id]), {"payment_type": payment_type}, format="json"
    )


def test_list_contains_only_own_gifts(api, user, staff):
    Gift.objects.create(user=user, name="mine", price=1, quantity=1)
    Gift.objects.create(user=staff, name="theirs", price=1, quantity=1)
    names = [g["name"] for g in api.get(reverse("gift_list")).data]
    assert names == ["mine"]


def test_buy_with_spins_keeps_balance_and_spins(api, user):
    user.profile.total_spins = 10
    user.profile.save()
    gift = Gift.objects.create(user=user, name="g", price=999, required_spins=10, quantity=2)
    resp = _buy(api, gift, "spins")
    assert (
        resp.status_code == 200 and resp.data["balance"] == 100 and resp.data["total_spins"] == 10
    )
    gift.refresh_from_db()
    assert gift.quantity == 1 and gift.is_active
    assert GiftPurchase.objects.filter(user=user, payment_type="spins").count() == 1


def test_not_enough_spins_or_coins(api, user):
    gift = Gift.objects.create(user=user, name="g", price=500, required_spins=10, quantity=1)
    assert _buy(api, gift, "spins").status_code == 400
    assert _buy(api, gift, "currency").status_code == 400
    gift.refresh_from_db()
    assert gift.quantity == 1 and GiftPurchase.objects.count() == 0


def test_sold_out_inactive_and_bad_payment_type(api, user):
    gift = Gift.objects.create(user=user, name="g", price=1, quantity=1)
    assert _buy(api, gift, "currency").status_code == 200
    assert _buy(api, gift, "currency").status_code == 400  # распродан
    inactive = Gift.objects.create(user=user, name="i", price=1, quantity=5, is_active=False)
    assert _buy(api, inactive, "currency").status_code == 400
    fresh = Gift.objects.create(user=user, name="f", price=1, quantity=5)
    assert _buy(api, fresh, "crypto").status_code == 400


def test_unknown_gift_is_404(api):
    import uuid

    resp = api.post(
        reverse("gift_buy", args=[uuid.uuid4()]), {"payment_type": "currency"}, format="json"
    )
    assert resp.status_code == 404
