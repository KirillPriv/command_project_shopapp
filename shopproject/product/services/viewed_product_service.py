from typing import List

from django.utils import timezone

from ..models import ViewedProduct


class ViewedProductService:
    """
    Сервис для управления просмотренными пользователем продуктами.
    """

    def __init__(self, user):
        self.user = user

    def add_product(self, product_id: int, product_name: str) -> None:
        """
        Добавляет продукт в список просмотренных или обновляет дату просмотра.

        Args:
            product_id: Идентификатор продукта
            product_name: Название продукта
        """
        existing_product = ViewedProduct.objects.filter(
            user=self.user, product_id=product_id
        ).first()

        if existing_product:
            existing_product.viewed_at = timezone.now()
            existing_product.save()
        else:
            ViewedProduct.objects.create(
                user=self.user,
                product_id=product_id,
                product_name=product_name,
                viewed_at=timezone.now(),
            )

        if ViewedProduct.objects.filter(user=self.user).count() > 20:
            ViewedProduct.objects.filter(user=self.user).order_by(
                "viewed_at"
            ).first().delete()

    def remove_product(self, product_id: int) -> None:
        """
        Удаляет продукт из списка просмотренных.

        Args:
            product_id: Идентификатор продукта
        """
        ViewedProduct.objects.filter(user=self.user, product_id=product_id).delete()

    def is_product_viewed(self, product_id: int) -> bool:
        """
        Проверяет, был ли продукт просмотрен пользователем.

        Args:
            product_id: Идентификатор продукта.

        Returns:
            True, если продукт просмотрен, иначе False.
        """
        return ViewedProduct.objects.filter(
            user=self.user, product_id=product_id
        ).exists()

    def get_viewed_products(self, limit=20) -> List[ViewedProduct]:
        """
        Возвращает список последних просмотренных продуктов.

        Args:
            limit: Максимальное количество продуктов.

        Returns:
            Список объектов ViewedProduct
        """
        return ViewedProduct.objects.filter(user=self.user).order_by("-viewed_at")[
            :limit
        ]

    def get_viewed_count(self) -> int:
        """
        Возвращает количество просмотренных пользователем продуктов.

        Returns:
            Количество записей ViewedProduct
        """
        return ViewedProduct.objects.filter(user=self.user).count()
