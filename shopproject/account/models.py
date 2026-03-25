import uuid

from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.core.exceptions import ValidationError
from django.db import models


class CustomUserManager(BaseUserManager):
    """Кастомный менеджер для модели User."""

    def create_user(self, username, email, password=None, **extra_fields):
        """Создаёт и возвращает обычного пользователя."""
        if not email:
            raise ValidationError("Email обязателен")

        email = self.normalize_email(email)
        user = self.model(
            username=username,
            email=email,
            is_staff=extra_fields.pop("is_staff", False),  # Добавлено
            is_active=extra_fields.pop("is_active", True),
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, username=None, password=None, **extra_fields):
        """Создаёт и возвращает суперпользователя."""
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        return self.create_user(
            username=username, email=email, password=password, **extra_fields
        )


class User(AbstractBaseUser, PermissionsMixin):
    """Расширенная модель пользователя."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = models.CharField(
        "Логин", max_length=150, unique=True, blank=True, null=True
    )
    email = models.EmailField("Email", unique=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField("Активен", default=True)
    is_staff = models.BooleanField("Доступ в админку", default=False)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "Пользователь"
        verbose_name_plural = "Пользователи"

    def __str__(self):
        return self.email


class Profile(models.Model):
    """Профиль пользователя с дополнительными данными."""

    ROLES = [
        ("admin", "Администратор"),
        ("customer", "Покупатель"),
        ("seller", "Продавец"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    roles = models.CharField(max_length=50, choices=ROLES, default="customer")
    first_name = models.CharField("Имя", max_length=150, blank=True)
    last_name = models.CharField("Фамилия", max_length=150, blank=True)
    phone = models.CharField("Телефон", max_length=20, blank=True, null=True)
    avatar = models.ImageField("Аватар", upload_to="avatars/", blank=True, null=True)
    is_admin = models.BooleanField(default=False)

    address = models.TextField("Адрес", blank=True)
    created_at = models.DateTimeField("Дата создания", auto_now_add=True)
    shop_name = models.CharField(
        "Название магазина", max_length=255, blank=True, null=True
    )
    shop_description = models.TextField("Описание магазина", blank=True)
    shop_logo = models.ImageField(
        "Логотип магазина", upload_to="shops/logos/", blank=True, null=True
    )

    def clean(self):
        """
        Универсальная валидация телефона: применяется и в админке, и в формах.
        Приводит к формату: 10 цифр без кода страны.
        """
        import re

        if self.phone:
            digits = re.sub(r"\D", "", self.phone)
            if len(digits) == 11 and digits.startswith("7"):
                self.phone = digits[1:]
            elif len(digits) == 10:
                self.phone = digits
            else:
                raise ValidationError(
                    "Телефон должен быть в формате: +7 (XXX) XXX-XX-XX"
                )

    def save(self, *args, **kwargs):
        """
        Переопределённый метод сохранения модели Profile.
        Автоматически обновляет связанные права пользователя при изменении роли.
        """

        if "admin" in self.roles:
            self.is_admin = True
            self.user.is_staff = True
            self.user.is_superuser = True
        elif self.roles == "seller":
            self.is_admin = False
            self.user.is_staff = True
            self.user.is_superuser = False
        else:
            self.is_admin = False
            self.user.is_staff = False
            self.user.is_superuser = False

        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Профиль"
        verbose_name_plural = "Профили"
        permissions = [
            ("seller_access", "Can access seller admin panel"),
        ]

    @property
    def full_name(self):
        """Динамическое свойство для полного имени"""
        return f"{self.first_name} {self.last_name}".strip()

    def __str__(self):
        return f"Profile-{self.id}" if self.id else "New Profile"
