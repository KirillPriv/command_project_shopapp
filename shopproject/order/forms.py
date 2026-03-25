import re
from typing import Optional

from django import forms
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from .models import Order

User = get_user_model()


class UserInfoForm(forms.Form):
    """
    Форма создания заказа, шаг 1 - данные пользователя
    """

    full_name = forms.CharField(label="ФИО", max_length=300)
    phone = forms.CharField(
        label="Телефон",
        max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "+7 (__) ___-__-__"}),
    )
    email = forms.EmailField(label="E-mail", max_length=254)
    password = forms.CharField(
        label="Пароль",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Тут можно изменить пароль",
            }
        ),
        required=False,
    )
    passwordReply = forms.CharField(
        label="Подтверждение пароля",
        widget=forms.PasswordInput(
            attrs={
                "placeholder": "Повторите пароль",
            }
        ),
        required=False,
    )

    class Meta:
        model = Order

    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)
        self.user = user
        if user and user.is_authenticated:
            profile = getattr(user, "profile", None)

            # Подставляем email
            self.fields["email"].initial = user.email

            # Подставляем имя
            if profile and (profile.first_name or profile.last_name):
                full_name = (
                    f"{profile.first_name or ''} {profile.last_name or ''}".strip()
                )
                self.fields["full_name"].initial = full_name

            # Подставляем телефон
            if profile and profile.phone:
                # self.fields["phone"].initial = f"+7{profile.phone}"
                digits = re.sub(r"\D", "", profile.phone or "")
                if len(digits) == 10:
                    self.initial["phone"] = (
                        f"+7 ({digits[0:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:10]}"
                    )
            # Убираем поля пароля для авторизованных
            self.fields.pop("password", None)
            self.fields.pop("passwordReply", None)

    def clean_phone(self):
        phone = self.cleaned_data["phone"]
        if not re.match(r"^\+7 \(\d{3}\) \d{3}-\d{2}-\d{2}$", phone):
            raise ValidationError("Введите номер в формате +7 (XXX) XXX-XX-XX")

        digits = re.sub(r"\D", "", phone)
        return digits[1:]

    def clean(self):
        cleaned_data = super().clean()
        if not self.user or not self.user.is_authenticated:
            email = cleaned_data.get("email")
            password = cleaned_data.get("password")
            passwordReply = cleaned_data.get("passwordReply")

            if User.objects.filter(email=email).exists():
                raise ValidationError(
                    "Пользователь с таким email уже зарегистрирован. Войдите в аккаунт."
                )

            if not password or not passwordReply:
                raise ValidationError("Введите пароль и его подтверждение.")

            if password != passwordReply:
                raise ValidationError("Пароли не совпадают.")

        return cleaned_data


class DeliveryForm(forms.Form):
    """
    Форма создания заказа, шаг 2 - выбор способа доставки и ввод адрекса
    """

    delivery_type = forms.ChoiceField(
        choices=Order.DELIVERY_CHOICES,
        label="Способ доставки",
        widget=forms.RadioSelect(attrs={"class": "form-control"}),
    )

    city = forms.CharField(
        label="Город",
        max_length=100,
        widget=forms.TextInput(
            attrs={"placeholder": "Например, Москва", "class": "form-control"}
        ),
    )

    address = forms.CharField(
        label="Адрес",
        max_length=300,
        widget=forms.TextInput(
            attrs={"placeholder": "Улица, дом, квартира", "class": "form-control"}
        ),
    )

    def to_delivery_json(self):
        """
        Собирает JSON-структуру для Order.delivery.
        """
        return {
            "city": self.cleaned_data["city"],
            "address": self.cleaned_data["address"],
        }


class PaymentForm(forms.Form):
    """
    Форма создания заказа, шаг 3 - выбор способа оплаты
    """

    PAYMENT_CHOICES = [
        ("card", "Онлайн картой"),
        ("random", "Онлайн со случайного чужого счета"),
    ]
    payment_type = forms.ChoiceField(
        choices=PAYMENT_CHOICES,
        label="Способ оплаты",
        widget=forms.RadioSelect(attrs={"class": "form-control"}),
    )


class ConfirmForm(forms.Form):
    comment = forms.CharField(
        label="Комментарий к заказу",
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control"}),
    )
    confirm = forms.BooleanField(label="Я подтверждаю заказ", required=True)
