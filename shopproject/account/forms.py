import re

from django import forms
from django.contrib.auth.password_validation import validate_password

from .models import Profile, User


class UserRegistrationForm(forms.ModelForm):
    """Форма регистрации для пользователя"""

    password = forms.CharField(label="Password", widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ("username", "email")

    def clean_password(self):
        """Метод для проверки password"""
        password = self.cleaned_data.get("password")
        validate_password(password)
        return password

    def clean_email(self):
        """Метод для проверки email"""
        email = self.cleaned_data.get("email")
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError("пользователь с таким email уже существует!")
        return email

    def clean_username(self):
        """Метод для проверки username"""
        username = self.cleaned_data.get("username")
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError("пользователь с таким username уже существует!")
        return username

    def save(self, commit=True):
        """Метод для хеширования и установки пароля"""
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])  # хэшируем пароль
        if commit:
            user.save()
        return user


class ProfileUpdateForm(forms.ModelForm):
    """Форма обновления полей для профиля"""

    full_name = forms.CharField(label="Имя и фамилия", max_length=300, required=False)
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
    phone = forms.CharField(
        label="Телефон",
        max_length=20,
        widget=forms.TextInput(attrs={"placeholder": "+7 (__) ___-__-__"}),
        required=False,
    )

    class Meta:
        model = Profile
        fields = (
            "avatar",
            "phone",
        )

    def __init__(self, *args, **kwargs):
        self.user = kwargs.pop("user", None)  # получить user, если передан
        super().__init__(*args, **kwargs)

        if self.instance:  # self.instance - это экземпляр класса Profile
            self.initial["full_name"] = (
                f"{self.instance.first_name} {self.instance.last_name}".strip()
            )
            if self.instance.phone:
                digits = re.sub(r"\D", "", self.instance.phone)
                if len(digits) == 10:
                    formatted = (
                        f"+7 ({digits[:3]}) {digits[3:6]}-{digits[6:8]}-{digits[8:]}"
                    )
                    self.initial["phone"] = formatted

    def clean(self):
        """Метод для проверки паролей"""
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        passwordReply = cleaned_data.get("passwordReply")

        if password or passwordReply:
            if not password or not passwordReply:
                self.add_error("passwordReply", "Оба поля пароля обязательны")
            elif password != passwordReply:
                self.add_error("passwordReply", "Пароли не совпадают!")
            else:
                try:
                    validate_password(password, user=self.user)
                except forms.ValidationError as e:
                    self.add_error("password", e)
        return cleaned_data

    def clean_phone(self):
        """Проверка валидации номера телефона"""
        phone = self.cleaned_data.get("phone")
        if not phone:
            return phone
        digits = re.sub(r"\D", "", phone)

        if len(digits) != 11 or not digits.startswith("7"):
            raise forms.ValidationError("Введите номер в формате +7 (XXX) XXX-XX-XX")

        return digits[1:]

    def clean_full_name(self):
        """Проверка имени"""
        full_name = self.cleaned_data.get("full_name", "").strip().split()
        if full_name:
            if len(full_name) != 2:
                raise forms.ValidationError("Введите имя и фамилию")
            self.instance.first_name = full_name[0]
            self.instance.last_name = full_name[1]
        return full_name

    def save(self, commit=True):
        """Сохранение профиля пользователя"""
        profile = super().save(commit=False)
        if commit:
            profile.save()
            if profile.user:
                user = profile.user
                new_password = self.cleaned_data.get("password")
                if new_password:
                    user.set_password(new_password)
                user.save()
        return profile
