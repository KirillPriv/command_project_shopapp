from django.db import models
from product.models import Product

from .default_settings import DEFAULT_SITE_SETTINGS


class Banner(models.Model):
    """
    Модель, представляющая баннер на главной странице.

    Атрибуты:
        description (CharField): Описание баннера.
        product (ForeignKey): Продукт, который используется в баннере.
        is_active (BooleanField): Флаг активности баннера.
    """

    description = models.CharField(max_length=400)
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Banner"
        verbose_name_plural = "Banners"
        db_table = "banners"

    def __str__(self):
        return self.product.name


class SiteSetting(models.Model):
    key = models.CharField("Ключ настройки", max_length=100, unique=True)
    value = models.CharField("Значение", max_length=255)

    class Meta:
        verbose_name = "Настройка сайта"
        verbose_name_plural = "Настройки сайта"

    @staticmethod
    def get(key, default=None):
        try:
            setting = SiteSetting.objects.get(key=key)
            config = DEFAULT_SITE_SETTINGS.get(key, {})
            type_ = config.get("type")
            if type_ == "bool":
                return setting.value.lower() == "true"
            elif type_ == "int":
                return int(setting.value)
            return setting.value
        except (SiteSetting.DoesNotExist, ValueError):
            return DEFAULT_SITE_SETTINGS.get(key, {}).get("default", default)

    def __str__(self):
        return f"{self.key}: {self.value}"
