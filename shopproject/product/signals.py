from catalog.utils import clear_catalog_queryset_cache
from django.core.cache import cache
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Product, ProductPrice, Review
import logging

logger = logging.getLogger(__name__)
logger.info("✅ product/signals.py loaded")


@receiver(post_save, sender=Product)
def invalidate_product_cache(instance, **kwargs):
    logger.info(f"<__> SIGNAL: invalidate_product_cache для Product {instance.id}")
    cache_key = f"product_details_{instance.id}"
    cache.delete(cache_key)

    # Удаляем кэш списка каталога
    clear_catalog_queryset_cache()
    logger.info("!!! Сработал сигнал 1")


@receiver(post_save, sender=ProductPrice)
def invalidate_product_price_cache(instance, **kwargs):
    logger.info(f"<__> SIGNAL: invalidate_product_cache для ProductPrice {instance.id}")
    product_id = instance.product.id
    cache_key = f"product_details_{product_id}"
    cache.delete(cache_key)

    # Удаляем кэш списка каталога
    clear_catalog_queryset_cache()
    logger.info("!!! Сработал сигнал 2")


@receiver(post_save, sender=Review)
def invalidate_review_cache(instance, **kwargs):
    logger.info(f"<__> SIGNAL: invalidate_product_cache для Review {instance.id}")
    product_id = instance.product_price.product.id
    cache_key = f"product_details_{product_id}"
    cache.delete(cache_key)

    # Удаляем кэш списка каталога
    clear_catalog_queryset_cache()
    logger.info("!!! Сработал сигнал 3")
