from typing import NoReturn

from django.apps import AppConfig


class CartConfig(AppConfig):
    """
    Конфигурация приложения 'cart'.

    Атрибуты:
        default_auto_field (str): Тип поля по умолчанию для автоматического первичного ключа.
        name (str): Имя приложения.
    """

    default_auto_field: str = "django.db.models.BigAutoField"
    name: str = "cart"

    def ready(self) -> NoReturn:
        """
        Метод вызывается при готовности приложения.

        Импортирует модуль signals, чтобы зарегистрировать обработчики сигналов,
        обеспечивая их подключение при старте приложения.
        """
        import cart.signals
