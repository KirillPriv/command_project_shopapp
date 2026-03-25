from typing import Any

from django import forms


class CartAddProductForm(forms.Form):
    """
    Форма для добавления товара в корзину с выбором количества и опцией обновления количества.

    Поля:
        quantity (TypedChoiceField): Поле выбора количества товара. Значения - целые числа от 1 до max_quantity.
        update (BooleanField): Флаг, указывающий, нужно ли обновить количество (True) или добавить к существующему (False).
    """

    quantity = forms.TypedChoiceField(coerce=int)
    update = forms.BooleanField(required=False, initial=False, widget=forms.HiddenInput)

    def __init__(self, *args: Any, max_quantity: int = 20, **kwargs: Any) -> None:
        """
        Инициализация формы с динамическим диапазоном выбора количества.

        Args:
            *args: Позиционные аргументы, передаваемые в базовый конструктор формы.
            max_quantity (int, optional): Максимальное количество товара для выбора. По умолчанию 20.
            **kwargs: Именованные аргументы, передаваемые в базовый конструктор формы.
        """
        super().__init__(*args, **kwargs)
        self.fields["quantity"].choices = [
            (i, str(i)) for i in range(1, max_quantity + 1)
        ]
