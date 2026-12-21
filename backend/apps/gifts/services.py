"""Покупка подарка за монеты или за накопленные спины (атомарно, с блокировками)."""

from django.db import transaction

from apps.users.services import lock_profile

from .models import Gift, GiftPurchase


@transaction.atomic
def purchase_gift(user, gift_id, payment_type: str) -> dict:
    """Покупает подарок пользователя. Бросает Gift.DoesNotExist / ValueError."""
    profile = lock_profile(user)
    gift = Gift.objects.select_for_update().get(pk=gift_id, user=user)

    if not gift.is_active or gift.quantity <= 0:
        raise ValueError("Подарок недоступен")

    if payment_type == "currency":
        if profile.balance < gift.price:
            raise ValueError("Недостаточно монет")
        profile.balance -= gift.price
        profile.save(update_fields=["balance", "updated_at"])
    elif payment_type == "spins":
        if profile.total_spins < gift.required_spins:
            raise ValueError("Недостаточно спинов")
    else:
        raise ValueError("Неверный тип оплаты")

    gift.quantity -= 1
    gift.save()  # Gift.save() сам выключает подарок при quantity == 0

    purchase = GiftPurchase.objects.create(user=user, gift=gift, payment_type=payment_type)
    return {
        "purchase": purchase,
        "balance": profile.balance,
        "total_spins": profile.total_spins,
    }
