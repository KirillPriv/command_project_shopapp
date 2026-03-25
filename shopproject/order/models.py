from typing import List

from django.db import models
from product.models import ProductPrice


class Order(models.Model):
    """
    Модель, представляющая заказ.

    Attributes:
        user (ForeignKey): Связь с моделью User.
        created_at (DateTimeField): Дата создания.
        status (CharField): Статус заказа на выбор.
        total_price (DecimalField): Итоговая цена заказа (максимальное кол-во цифр - 8, цифр после запятой - 2).
        is_active (BooleanField): Является ли заказ активным (по умолчанию True).
        discount (BooleanField): Применена ли скидка (по умолчанию False).
        delivery_type (CharField): Тип доставки на выбор (по умолчанию 'Стандарт').
        delivery (JSONField): Информация о доставке в виде JSON.
    """

    STATUS_CHOICES: List[tuple[str, str]] = [
        ("Оформлен", "Оформлен"),
        ("Не оплачено", "Не оплачено"),
        ("Оплачено", "Оплачено"),
    ]
    DELIVERY_CHOICES: List[tuple[str, str]] = [
        ("Стандарт", "Стандарт"),
        ("Экспресс", "Экспресс"),
        ("Самовывоз", "Самовывоз"),
    ]
    user = models.ForeignKey("account.User", on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=11, choices=STATUS_CHOICES, default="Placed", db_index=True
    )
    total_price = models.DecimalField(default=0, max_digits=8, decimal_places=2)
    is_active = models.BooleanField(default=True)
    discount = models.BooleanField(default=False)
    delivery_type = models.CharField(
        max_length=9, choices=DELIVERY_CHOICES, default="Standard", db_index=True
    )
    delivery = models.JSONField(
        verbose_name="Доставка",
        help_text="Информация о способе доставки",
        default=dict,
        blank=True,
        null=True,
    )

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "orders"
        verbose_name = "Order"
        verbose_name_plural = "Orders"

    def __str__(self) -> str:
        """
        Возвращает строковое представление объекта (цену заказа).
        """
        return f"Order(pk={self.pk}, total_price={self.total_price})"


class OrderItem(models.Model):
    """
    Модель, представляющая один товар из заказа.

    Attributes:
        order (ForeignKey): Связь с моделью Order.
        product_price (ForeignKey): Связь с моделью ProductPrice.
        quantity (IntegerField): Количество единиц товара.
        item_price (DecimalField): Итоговая цена товара (максимальное кол-во цифр - 8, цифр после запятой - 2).
    """

    order = models.ForeignKey(Order, on_delete=models.CASCADE)
    product_price = models.ForeignKey(
        ProductPrice, on_delete=models.CASCADE, related_name="order_items"
    )
    quantity = models.IntegerField(verbose_name="Количество единиц товара")
    item_price = models.DecimalField(default=0, max_digits=8, decimal_places=2)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "orders_item"
        verbose_name = "OrderItem"
        verbose_name_plural = "OrdersItem"

    def __str__(self) -> str:
        """
        Возвращает строковое представление объекта (название товара).
        """
        return (
            f"OrderItem(pk={self.pk}, product_name={self.product_price.product.name!r})"
        )
