from typing import List

from django.http import HttpRequest

from ..models import Product


class ComparisonService:
    """Сервис для управления списком сравнения товаров с использованием сессии."""

    def __init__(self, request: HttpRequest) -> None:
        self.session = request.session
        comparison = self.session.get("comparison")
        if not comparison:
            comparison = self.session["comparison"] = []
        self.comparison = comparison

    def add_product(self, product_id: int) -> None:
        """
        Добавляет продукт в список сравнения по его ID.

        Args:
            product_id: Идентификатор продукта.
        """
        product_id_str = str(product_id)
        if product_id_str not in self.comparison:
            self.comparison.append(product_id_str)
            self.session.modified = True

    def remove_product(self, product_id: int) -> None:
        """
        Удаляет продукт из списка сравнения по его ID.

        Args:
            product_id: Идентификатор продукта.
        """
        product_id_str = str(product_id)
        if product_id_str in self.comparison:
            self.comparison.remove(product_id_str)
            self.session.modified = True

    def get_products(self, limit=4) -> List[Product]:
        """
        Возвращает список продуктов из сравнения, отсортированный по порядку добавления.

        Args:
            limit: Максимальное количество возвращаемых продуктов.

        Returns:
            Список объектов Product.
        """
        from ..models import Product

        product_ids = [int(pid) for pid in self.comparison]
        products = Product.objects.filter(id__in=product_ids)
        ordered_products = sorted(
            products, key=lambda p: self.comparison.index(str(p.id))
        )
        return ordered_products[:limit]
