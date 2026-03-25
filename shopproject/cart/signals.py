from typing import Any

from django.contrib.auth.models import User
from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.http import HttpRequest


@receiver(user_logged_in)
def merge_cart_on_login(
    sender: Any, request: HttpRequest, user: User, **kwargs: Any
) -> None:
    """
    Обрабатывает слияние корзины анонимного пользователя с корзиной авторизованного пользователя при входе.

    При входе пользователя в систему из сессии извлекается корзина анонимного пользователя ('cart_anonymous')
    и корзина пользователя ('cart_auth_user_{user.id}'). Эти две корзины объединяются с суммированием
    количеств одинаковых товаров. После успешного слияния анонимная корзина удаляется из сессии.

    Args:
        sender (Any): Класс, отправляющий сигнал (в данном случае, User).
        request (HttpRequest): Объект HTTP-запроса.
        user (User): Объект пользователя, вошедшего в систему.
        **kwargs (Any): Дополнительные именованные аргументы, передаваемые сигналом.
    """
    session = request.session
    anonymous_cart = session.get("cart_anonymous", {})
    user_cart_key = f"cart_auth_user_{user.id}"
    user_cart = session.get(user_cart_key, {})

    merged_cart = user_cart.copy()

    for product_id, item in anonymous_cart.items():
        if product_id in merged_cart:
            merged_cart[product_id]["quantity"] += item["quantity"]
        else:
            merged_cart[product_id] = item

    session[user_cart_key] = merged_cart

    if "cart_anonymous" in session:
        del session["cart_anonymous"]

    session.modified = True
