from decimal import Decimal
from typing import Any, Dict, Iterator

from product.models import ProductPrice
from product.services.discount_service import DiscountService


class Cart(object):
    def __init__(self, request) -> None:
        """
        Инициализирует корзину, используя сессию из HTTP-запроса.

        Корзина хранится в сессии под ключом:
            - 'cart_auth_user_{user_id}' для авторизованных пользователей
            - 'cart_anonymous' для анонимных пользователей
        """
        self.session = request.session
        if request.user.is_authenticated:
            self.session_key = f"cart_auth_user_{request.user.id}"
        else:
            self.session_key = "cart_anonymous"

        self.cart = self.session.get(self.session_key, {})
        if not self.cart:
            self.cart = self.session[self.session_key] = {}

    def add(
        self,
        product_price: ProductPrice,
        quantity: int = 1,
        update_quantity: bool = False,
    ) -> int:
        """
        Добавляет товар в корзину или обновляет его количество,
        корректно списывая и возвращая товар на склад.

        Args:
            product_price (ProductPrice): Объект цены товара, который добавляется в корзину.
            quantity (int): Количество товара для добавления.
            update_quantity (bool): Если True, обновляет количество товара до заданного,
                                              если False - увеличивает на заданное количество.

        Returns:
            int: Итоговое количество товара в корзине после добавления или обновления.
        """
        product_price_id = str(product_price.id)

        if product_price_id not in self.cart:
            self.cart[product_price_id] = {
                "quantity": 0,
                "price": str(product_price.price),
                "product_id": str(product_price.product.id),
                "seller_id": str(product_price.seller.id),
            }

        current_quantity = self.cart[product_price_id]["quantity"]

        if update_quantity:
            new_quantity = quantity
        else:
            new_quantity = current_quantity + quantity

        max_quantity = current_quantity + product_price.stock

        if new_quantity > max_quantity:
            new_quantity = max_quantity

        delta = new_quantity - current_quantity

        if delta > 0:
            product_price.stock -= delta
            product_price.save()
        elif delta < 0:
            product_price.stock += -delta
            product_price.save()

        self.cart[product_price_id]["quantity"] = new_quantity
        self.save()
        return new_quantity

    def save(self) -> None:
        """
        Сохраняет изменения корзины в сессии и помечает сессию как изменённую.
        """
        self.session[self.session_key] = self.cart
        self.session.modified = True

    def remove(self, product_price: ProductPrice) -> None:
        """
        Удаляет товар из корзины.

        Args:
            product_price (ProductPrice): Объект цены товара, который нужно удалить из корзины.
        """
        product_price_id = str(product_price.id)
        if product_price_id in self.cart:
            quantity = self.cart[product_price_id]["quantity"]
            product_price.stock += quantity
            product_price.save()

            del self.cart[product_price_id]
            self.save()

    def __iter__(self) -> Iterator[Dict[str, Any]]:
        """
        Итератор по товарам в корзине с дополнительными данными из базы.

        Yields:
            dict: Словарь с информацией о товаре.
        """
        product_price_ids = list(self.cart.keys())
        product_prices = ProductPrice.objects.select_related(
            "product", "seller"
        ).filter(id__in=product_price_ids)

        existing_ids = set(str(product_price.id) for product_price in product_prices)
        removed = False

        for product_price_id in product_price_ids:
            if product_price_id not in existing_ids:
                del self.cart[product_price_id]
                removed = True

        if removed:
            self.save()

        discount_items = []
        items = []

        for product_price in product_prices:
            cart_item = self.cart[str(product_price.id)].copy()
            discount_items.append(
                {
                    "product": product_price.product,
                    "price": Decimal(cart_item["price"]),
                    "quantity": cart_item["quantity"],
                }
            )
            item = {
                "product_price": product_price,
                "product": product_price.product,
                "seller": product_price.seller,
                "price": Decimal(cart_item["price"]),
                "quantity": cart_item["quantity"],
            }
            item["total_price"] = item["price"] * item["quantity"]
            items.append(item)

            # Применяем скидки
        discount_service = DiscountService()
        discounted_items = discount_service.apply_cart_discount(discount_items)

        if not discounted_items:
            for item in items:
                yield item
            return

        for discounted_item in discounted_items:
            product = discounted_item["product"]
            price_item = next((it for it in items if it["product"] == product), None)
            if price_item:
                price_item["discounted_price"] = discounted_item["discounted_price"]
                price_item["discount_applied"] = discounted_item["discount_applied"]
                price_item["original_price"] = discounted_item["original_price"]
                yield price_item

    def __len__(self) -> int:
        """
        Возвращает общее количество товаров в корзине.

        Returns:
            int: Общее количество товаров.
        """
        return sum(item["quantity"] for item in self.cart.values())

    def get_total_discounted_price(self) -> Decimal:
        """
        Вычисляет общую стоимость всех товаров в корзине.

        Returns:
            Decimal: Общая стоимость корзины.
        """
        total = Decimal("0")
        for item in self:
            price = item.get("discounted_price", item["price"])
            total += price * item["quantity"]
        return total

    def clear(self) -> None:
        """
        Очищает корзину, удаляя её из сессии.
        """
        if self.session_key in self.session:
            del self.session[self.session_key]
            self.session.modified = True
