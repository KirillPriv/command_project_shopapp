import logging

from catalog.models import Category
from django.core.cache import cache
from django.db.models import Exists, OuterRef, Q
from product.models import Product

from shopproject.settings.components.common import CACHE_TIME

logger = logging.getLogger(__name__)


def get_active_categories():
    """
    Получение активных категорий с кэшем и защитой от невалидных данных.
    """
    cache_key = "active_categories"
    categories = cache.get(cache_key)

    # Проверяем валидность объектов (pk обязательно должен быть)
    if not categories or any(getattr(cat, "pk", None) is None for cat in categories):
        print("=" * 10, "Кэша нет")
        active_products = Product.objects.filter(
            category=OuterRef("pk"), is_active=True
        )
        categories = list(
            Category.objects.filter(
                Q(is_active=True) & Exists(active_products)
            ).distinct()
        )
        cache.set(cache_key, categories, CACHE_TIME)
    return categories


def clear_category_cache():
    """Сброс кеша активных категорий"""
    cache_key = "active_categories"
    cache.delete(cache_key)


def clear_catalog_cache():
    """Сброс кеша каталога"""
    cache_key = "catalog_product_list"
    cache.delete(cache_key)


def clear_catalog_queryset_cache():
    """
    Удаляет все закэшированные ключи для ProductCatalogView и сбрасывает трекер ключей.
    """
    key_tracker = cache.get("catalog_cache_keys", [])
    logger.info(">>>>>> Очистка ключей кэша:", key_tracker)
    for key in key_tracker:
        cache.delete(key)
    cache.delete("catalog_cache_keys")
