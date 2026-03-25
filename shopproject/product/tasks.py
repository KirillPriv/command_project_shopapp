from celery import shared_task
from product.models import UpdateViewProduct


@shared_task
def reset_view_counter_each_week_or_month(period: str):
    """
    Функция, обнуляет счетчики для всех экземпляров UpdateViewProduct

    Attributes:
        period (str): период обнуления (month/week)
    """
    valid_periods = {
        "month": {"count_month": 0},
        "week": {"count_week": 0},
    }

    if period not in valid_periods:
        raise ValueError('Некорректный период. Используйте "week" или "month".')

    UpdateViewProduct.objects.update(**valid_periods[period])
