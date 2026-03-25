from typing import Dict, List

from django.contrib.auth import get_user_model

from ..models import ProductPrice, Review

User = get_user_model()


def get_reviews(
    product_price: ProductPrice, limit: int = 5, offset: int = 0
) -> List[Review]:
    """
    Получить список отзывов по товару (или цене товара), отсортированных по дате создания (новые первыми).

    Args:
        product (ProductPrice): Объект, для которого запрашиваются отзывы.
        limit (int): Количество отзывов, которое нужно вернуть.
        offset (int): Смещение для пагинации.

    Returns:
        List[Review]: Список отзывов.
    """
    return Review.objects.filter(product_price=product_price).order_by("-created_at")[
        offset : offset + limit
    ]


def add_review(
    product_price: ProductPrice, user: User, text: str, rating: int
) -> Dict[str, object]:
    """
    Добавляет отзыв в базу данных.

    Args:
        product (ProductPrice): Объект, к которому относится отзыв.
        user (User): Пользователь, оставивший отзыв.
        text (str): Текст отзыва.
        rating (int): Оценка отзыва (1–5).

    Returns:
        dict: Ответ с информацией о добавленном отзыве.
    """
    review = Review.objects.create(
        product_price=product_price, user=user, text=text, rating=rating
    )
    return {
        "status": "ok",
        "review_id": review.id,
        "message": "Отзыв успешно добавлен.",
    }


def get_review_count(product_price: ProductPrice) -> int:
    """
    Получить количество отзывов для указанного товара.

    Args:
        product (ProductPrice): Объект товара (или цены товара).

    Returns:
        int: Общее количество отзывов.
    """
    return Review.objects.filter(product_price=product_price).count()
