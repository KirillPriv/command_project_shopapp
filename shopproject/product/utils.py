from typing import List

from django.core.cache import cache
from django.db.models import Max
from product.models import Product, UpdateViewProduct

from shopproject.celery import app
from shopproject.settings import CACHE_TIME

CACHE_KEY = "active_top_products"


def get_top_product_by_field(field: str) -> List[Product]:
    """
    Функция для получения списка топ товаров, по заданному полю

    Attributes:
        field (str): Поле, по которому нужно сделать запрос - count, count_week, count_month
    """
    count = UpdateViewProduct.objects.aggregate(Max(field)).get(field + "__max")
    if count is None:
        return []
    update_views = UpdateViewProduct.objects.filter(**{field: count}).select_related(
        "product"
    )
    return [uv.product for uv in update_views]


def get_active_top_products():
    """
    Получение топ 3 товаров с кэшем:
        - за всё время
        - за месяц
        - за неделю
    """

    top = cache.get(CACHE_KEY)
    if top:
        return top

    top = {}
    fields = ["count", "count_week", "count_month"]
    labels = [
        "За всё время",
        "За месяц",
        "За неделю",
    ]

    used_products = set()

    for field, label in zip(fields, labels):
        top_products = get_top_product_by_field(field)
        for product in top_products:
            if product not in used_products:
                top[label] = product
                used_products.add(product)
                break
        else:
            top[label] = None
    cache.set(CACHE_KEY, top, CACHE_TIME)
    return top


def clear_top_product_cache():
    """Сброс кеша топ товаров"""
    cache.delete(CACHE_KEY)
