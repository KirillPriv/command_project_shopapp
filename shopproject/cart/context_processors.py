from django.http import HttpRequest

from .cart import Cart


def get_cart(request: HttpRequest) -> dict:
    """
    Контекстный процессор для добавления объекта корзины в контекст шаблонов.

    Args:
        request (HttpRequest): Объект HTTP-запроса.

    Returns:
        dict: Словарь с ключом 'cart' и значением экземпляра Cart.
    """
    return {"cart": Cart(request)}


def cart_item_count(request):
    """
    Контекстный процессор для получения кол-во товаров в корзине.

    Args:
        request (HttpRequest): Объект HTTP-запроса.

    Returns:
        dict: Словарь с ключом 'cart_item_count' и значением —
              общее количество единиц товаров в корзине.
    """
    return {"cart_item_count": len(Cart(request))}


def cart_price_count(request):
    """
    Контекстный процессор для получения полной стоимости товаров в корзине.

    Args:
        request (HttpRequest): Объект HTTP-запроса.

    Returns:
        dict: Словарь с ключом 'cart_item_count' и значением —
              общее количество единиц товаров в корзине.
    """
    return {"cart_item_price": Cart(request).get_total_discounted_price()}
