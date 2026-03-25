import random

from django.core.exceptions import ValidationError
from order.models import Order


class PaymentService:
    ERROR_MESSAGES = [
        "Недостаточно средств на карте",
        "Карта заблокирована",
        "Превышен лимит операций",
        "Ошибка соединения с банком",
        "Неверный срок действия карты",
    ]

    @classmethod
    def process_payment(cls, order_id, card_number, amount):
        """
        Обрабатывает платеж
        Возвращает tuple: (success: bool, error_message: str)
        """
        try:
            order = Order.objects.get(pk=order_id)
            if (
                not str(card_number).isdigit() or len(str(card_number)) > 8
            ):  # 8 цифр - это по ТЗ
                raise ValidationError("Неверный формат номера карты")

            card_number = int(card_number)

            # обработка платежа (из ТЗ)
            if card_number % 2 == 0 and card_number % 10 != 0:
                return True, "Оплата подтверждена"
            else:
                error_msg = random.choice(cls.ERROR_MESSAGES)
                return False, error_msg

        except Order.DoesNotExist:
            raise ValidationError("Заказ не найден")
        except Exception as e:
            return False, str(e)
