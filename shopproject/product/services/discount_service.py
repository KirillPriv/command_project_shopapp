from decimal import Decimal

from django.db.models import Max, Q

from ..models import (
    BundleDiscount,
    CartDiscount,
    Product,
    ProductDiscount,
    ProductPrice,
)


class DiscountService:
    def __init__(self, now=None):
        from django.utils.timezone import now as tz_now

        self.now = now or tz_now()

    def _filter_active_discounts(self, qs):
        return qs.filter(
            is_active=True,
            start_date__lte=self.now,
        ).filter(Q(end_date__isnull=True) | Q(end_date__gte=self.now))

    # --------- Скидки на товар ---------
    def get_discounts_for_product(self, product: Product):
        return self._filter_active_discounts(
            ProductDiscount.objects.filter(
                Q(products=product) | Q(categories__in=[product.category])
            ).distinct()
        )

    def get_best_discount_for_product(self, product: Product, base_price: Decimal):
        discounts = self.get_discounts_for_product(product)
        if not discounts.exists():
            return None

        best_discount = None
        best_savings = Decimal("0")

        for discount in discounts:
            discounted_price = self._calculate_price_with_discount(base_price, discount)
            savings = base_price - discounted_price

            if savings > best_savings:
                best_savings = savings
                best_discount = discount

        return best_discount

    def _calculate_price_with_discount(self, base_price: Decimal, discount):
        if discount.discount_type == "percent":
            return base_price * (1 - Decimal(discount.value) / 100)
        elif discount.discount_type == "amount":
            return max(base_price - Decimal(discount.value), 0)
        elif discount.discount_type == "fixed_price":
            return Decimal(discount.value)
        return base_price

    def calculate_discounted_price(self, product: Product, base_price: Decimal = None):
        if base_price is None:
            price_qs = ProductPrice.objects.filter(product=product, is_active=True)
            base_price = price_qs.aggregate(max_price=Max("price"))["max_price"]
            if base_price is None:
                return None

        discount = self.get_best_discount_for_product(product, base_price)
        if not discount:
            return base_price

        return self._calculate_price_with_discount(base_price, discount)

    # --------- Скидки на корзину ---------
    def _cart_discount_applies(self, discount, cart_items, total_price):
        total_count = len(cart_items)
        if discount.min_total_price and total_price < discount.min_total_price:
            return False
        if discount.max_total_price and total_price > discount.max_total_price:
            return False
        if discount.min_items_count and total_count < discount.min_items_count:
            return False
        if discount.max_items_count and total_count > discount.max_items_count:
            return False
        return True

    def get_best_cart_discount(self, cart_items):
        cart_discounts = self._filter_active_discounts(CartDiscount.objects.all())
        if not cart_discounts.exists():
            return None

        total_price = sum(item["price"] for item in cart_items)

        best_discount = None
        best_savings = Decimal("0")

        for discount in cart_discounts:
            if not self._cart_discount_applies(discount, cart_items, total_price):
                continue

            savings = self._calculate_cart_discount_savings(cart_items, discount)
            if savings > best_savings:
                best_savings = savings
                best_discount = discount

        return best_discount

    def _calculate_cart_discount_savings(self, cart_items, discount):
        savings = Decimal("0")
        for item in cart_items:
            price = item["price"]
            quantity = item.get("quantity", 1)

            if discount.discount_type == "percent":
                savings += price * Decimal(discount.value) / 100 * quantity
            elif discount.discount_type == "amount":
                savings += Decimal(discount.value) * quantity
            elif discount.discount_type == "fixed_price":
                savings += max(price - Decimal(discount.value), 0) * quantity
        return savings

    # --------- Скидки на набор ---------
    def get_best_bundle_discount(self, cart_items):
        bundle_discounts = self._filter_active_discounts(BundleDiscount.objects.all())
        if not bundle_discounts.exists():
            return None

        products = [item["product"] for item in cart_items]

        best_discount = None
        best_savings = Decimal("0")

        for discount in bundle_discounts:
            has_group1 = any(
                p in discount.group1_products.all()
                or p.category in discount.group1_categories.all()
                for p in products
            )
            has_group2 = any(
                p in discount.group2_products.all()
                or p.category in discount.group2_categories.all()
                for p in products
            )
            if not (has_group1 and has_group2):
                continue

            savings = self._calculate_cart_discount_savings(cart_items, discount)
            if savings > best_savings:
                best_savings = savings
                best_discount = discount

        return best_discount

    # --------- Применение лучших скидок ---------
    def apply_cart_discount(self, cart_items):
        total_price = sum(item["price"] for item in cart_items)

        # Скидка на корзину
        cart_discount = self.get_best_cart_discount(cart_items)
        cart_items_cart = (
            self._apply_discount_to_cart(cart_items, cart_discount)
            if cart_discount
            else []
        )
        savings_cart = self._calculate_total_savings(cart_items, cart_items_cart)

        # Скидка на набор
        bundle_discount = self.get_best_bundle_discount(cart_items)
        cart_items_bundle = (
            self._apply_discount_to_cart(cart_items, bundle_discount)
            if bundle_discount
            else []
        )
        savings_bundle = self._calculate_total_savings(cart_items, cart_items_bundle)

        # Скидки по товарам отдельно
        cart_items_individual = []
        savings_individual = Decimal("0")
        for item in cart_items:
            product = item["product"]
            price = item["price"]
            quantity = item.get("quantity", 1)
            discounted_price = self.calculate_discounted_price(product, price)
            savings = (price - discounted_price) * quantity
            cart_items_individual.append(
                {
                    "product": product,
                    "original_price": price,
                    "discounted_price": discounted_price,
                    "discount_applied": discounted_price < price,
                    "quantity": quantity,
                }
            )
            savings_individual += savings

        # Выбираем вариант с наибольшей выгодой
        best = max(
            [
                ("cart", savings_cart, cart_items_cart),
                ("bundle", savings_bundle, cart_items_bundle),
                ("individual", savings_individual, cart_items_individual),
            ],
            key=lambda x: x[1],
        )

        return best[2]

    def _apply_discount_to_cart(self, cart_items, discount):
        result = []
        for item in cart_items:
            old_price = item["price"]
            quantity = item.get("quantity", 1)

            if discount.discount_type == "percent":
                new_price = old_price * (1 - Decimal(discount.value) / 100)
            elif discount.discount_type == "amount":
                new_price = max(old_price - Decimal(discount.value), 0)
            elif discount.discount_type == "fixed_price":
                new_price = Decimal(discount.value)
            else:
                new_price = old_price

            result.append(
                {
                    "product": item["product"],
                    "original_price": old_price,
                    "discounted_price": new_price,
                    "discount_applied": True,
                    "quantity": quantity,
                }
            )
        return result

    def _calculate_total_savings(self, original_items, discounted_items):
        total = Decimal("0")
        for orig, disc in zip(original_items, discounted_items):
            quantity = disc.get("quantity", 1)
            total += (orig["price"] - disc["discounted_price"]) * quantity
        return total
