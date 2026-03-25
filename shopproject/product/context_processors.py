from django.http import HttpRequest

from .utils import get_active_top_products


def get_top_products(request: HttpRequest) -> dict:
    """
    Context processor для добавления топ товаров во все шаблоны.
    """
    return {"top_products": get_active_top_products()}
