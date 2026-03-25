from datetime import datetime

from account.models import Profile, User
from catalog.models import Category
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Product(models.Model):
    """
    Модель, представляющая продукт.

    Attributes:
        name (CharField): Название продукта (максимальная длина - 100 символов).
        description (TextField): Описание продукта.
        brand (CharField): Бренд продукта (максимальная длина - 100 символов).
        category (ForeignKey): Категория продукта.
            При удалении связанной категории удаляются все продукты этой категории.
        image (ImageField): Изображение продукта.
        is_active (BooleanField): Флаг, указывающий, продан ли продукт.
        created_at (DateTimeField): Дата создания продукта.
    """

    name: str = models.CharField(max_length=100)
    description: str = models.TextField()
    brand: str = models.CharField(max_length=100)
    category: Category = models.ForeignKey("catalog.Category", on_delete=models.CASCADE)
    image: str | None = models.ImageField(
        upload_to="product_images/", blank=True, null=True
    )
    is_active: bool = models.BooleanField(default=False)
    created_at: datetime = models.DateTimeField(auto_now_add=True)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "products"
        verbose_name = "Product"
        verbose_name_plural = "Products"

    def __str__(self) -> str:
        """
        Возвращает строковое представление объекта (название продукта).
        """
        status = "Активен" if self.is_active else "Неактивен"
        category_name = self.category.name if self.category else "Без категории"
        return f"{self.name} (Бренд: {self.brand}, Категория: {category_name}, Статус: {status})"

    def get_absolute_url(self):
        """
        Возвращает абсолютный URL для детального просмотра продукта.
        """
        return reverse("product:product_detail_view", args=[self.pk])


class ProductPrice(models.Model):
    """
    Модель, представляющая цену товара.

    Attributes:
        product (ForeignKey): Связь с моделью Product.
        profile (ForeignKey): Связь с моделью Profile.
        price (DecimalField): Цена товара.
        stock (IntegerField): Количество товара на складе.
        updated_at (DateTimeField): Дата последнего обновления.
    """

    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="prices", verbose_name="Товар"
    )
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="product_prices",
        verbose_name="Продавец",
    )
    price = models.DecimalField(
        verbose_name="Цена",
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
        help_text="Цена должна быть больше 0",
    )
    stock = models.PositiveIntegerField(verbose_name="Количество в наличии", default=0)
    updated_at = models.DateTimeField(verbose_name="Дата обновления", auto_now=True)
    is_active: bool = models.BooleanField(default=False)

    def __str__(self):
        """
        Возвращает строковое представление объекта (цена товара).
        """
        return f"{self.product.name} — {self.price} ₽ ({self.seller.profile.shop_name or self.seller.email})"

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "product_prices"
        verbose_name = "Product Price"
        verbose_name_plural = "Product Prices"


class Review(models.Model):
    """
    Модель, представляющая отзыв к товару.

    Attributes:
        user (ForeignKey): Связь с моделью User.
        product_price (ForeignKey): Связь с моделью ProductPrice.
        rating (IntegerField): Оценка товара.
        text (TextField): Текст отзыва.
        created_at (DateTimeField): Дата создания отзыва.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
    )

    product_price = models.ForeignKey(
        ProductPrice, on_delete=models.PROTECT, related_name="review"
    )

    rating = models.IntegerField()
    text = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "reviews"
        verbose_name = "Review"
        verbose_name_plural = "Reviews"

    def __str__(self) -> str:
        """
        Возвращает строковое представление объекта (текст отзыва).
        """
        return self.text[:50] if self.text else f"Review #{self.id}"


class ProductAttribute(models.Model):
    """
    Модель, представляющая название параметра и его единицу измерения.

    Attributes:
        name (CharField): Название параметра.
        unit (CharField): Единица измерения параметра.
    """

    name = models.CharField(max_length=100)
    unit = models.CharField(max_length=20, blank=True, null=True)

    def __str__(self):
        """
        Возвращает строковое представление объекта (название параметра и его единицу измерения).
        """
        return f"{self.name} ({self.unit})" if self.unit else self.name


class ProductAttributeValue(models.Model):
    """
    Модель, связывающая товар, параметр и его значение.

    Attributes:
        product (ForeignKey): Связь с моделью Product
        attribute (ForeignKey): Связь с моделью ProductAttribute.
        value(CharField): Значение параметра товара
    """

    product = models.ForeignKey(
        "Product", on_delete=models.CASCADE, related_name="attribute_values"
    )
    attribute = models.ForeignKey("ProductAttribute", on_delete=models.CASCADE)
    value = models.CharField(max_length=255)
    value_bool = models.BooleanField(null=True, blank=True)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            unique_together: Список полей, значения которых должны быть уникальны в сочетании.
                В данном случае, один и тот же атрибут не может быть указан дважды для одного товара.
        """

        unique_together = ("product", "attribute")


class ViewedProduct(models.Model):
    """
    Модель, представляющая историю просмотра  товара.

    Attributes:
        user (ForeignKey): Связь с моделью User
        product (ForeignKey): Связь с моделью Product.
        viewed_at(CharField): Время просмотра.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
        """

        db_table = "viewed_product"

    def __str__(self):
        """
        Возвращает строковое представление объекта (товар, пользователь - время).
        """
        return f"{self.product}, {self.user} - {self.viewed_at}"


class BaseDiscount(models.Model):
    """
    Абстрактная базовая модель для различных типов скидок.

    Attributes:
        title (CharField): Название акции.
        description (TextField): Описание акции, может быть пустым.
        start_date (DateTimeField): Дата и время начала действия скидки.
        end_date (DateTimeField): Дата и время окончания действия скидки, может быть пустым.
        is_active (BooleanField): Флаг активности скидки, автоматически устанавливается при сохранении.
        discount_type (CharField): Тип скидки, выбор из процентной, фиксированной суммы или фиксированной цены.
        value (FloatField): Значение скидки, обязательно больше 0.01.

    """

    title = models.CharField(max_length=255, verbose_name="Название акции")
    description = models.TextField(verbose_name="Описание", blank=True, null=True)
    start_date = models.DateTimeField(verbose_name="Дата начала")
    end_date = models.DateTimeField(
        verbose_name="Дата окончания", blank=True, null=True
    )
    is_active = models.BooleanField(default=True, verbose_name="Активна")

    DISCOUNT_TYPE_CHOICES = [
        ("percent", "Процент"),
        ("amount", "Фиксированная скидка"),
        ("fixed_price", "Фиксированная стоимость"),
    ]
    discount_type = models.CharField(max_length=20, choices=DISCOUNT_TYPE_CHOICES)
    value = models.FloatField(validators=[MinValueValidator(0.01)])

    class Meta:
        """
        Метаданные модели.

        Attributes:
            abstract: Модель является абстрактной и не создает таблицу в БД.
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        abstract = True

        db_table = "discounts"
        verbose_name = "Discount"
        verbose_name_plural = "Discounts"

    def clean(self):
        """
        Проверяет, что дата окончания скидки не раньше даты начала.
        """
        super().clean()
        if self.end_date and self.start_date and self.end_date < self.start_date:
            raise ValidationError(
                {"end_date": "Дата окончания не может быть раньше даты начала."}
            )

    def save(self, *args, **kwargs):
        """
        Выполняет полную валидацию модели перед сохранением.
        """
        now = timezone.now()
        if self.start_date <= now and (self.end_date is None or self.end_date >= now):
            self.is_active = True
        else:
            self.is_active = False

        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        """
        Возвращает строковое представление объекта (название, тип скидки).
        """
        return f"{self.title} — {self.discount_type}% "


class ProductDiscount(BaseDiscount):
    """
    Модель скидки, применяемой к отдельным товарам и категориям.

    Attributes:
        products (ManyToManyField): Связь с товарами, к которым применяется скидка.
        categories (ManyToManyField): Связь с категориями товаров для скидки.
    """

    products = models.ManyToManyField(
        Product, blank=True, related_name="product_discounts"
    )
    categories = models.ManyToManyField(
        Category, blank=True, related_name="category_discounts"
    )

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "product_discounts"
        verbose_name = "Скидка на товар"
        verbose_name_plural = "Скидки на товары"


class BundleDiscount(BaseDiscount):
    """
    Модель скидки, применяемой к наборам товаров, разделенным на две группы.

    Attributes:
        group1_products (ManyToManyField): Товары первой группы набора.
        group1_categories (ManyToManyField): Категории первой группы набора.
        group2_products (ManyToManyField): Товары второй группы набора.
        group2_categories (ManyToManyField): Категории второй группы набора.
    """

    group1_products = models.ManyToManyField(
        Product, related_name="bundle_group1_products", blank=True
    )
    group1_categories = models.ManyToManyField(
        Category, related_name="bundle_group1_categories", blank=True
    )

    group2_products = models.ManyToManyField(
        Product, related_name="bundle_group2_products", blank=True
    )
    group2_categories = models.ManyToManyField(
        Category, related_name="bundle_group2_categories", blank=True
    )

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "bundle_discounts"
        verbose_name = "Скидка на набор"
        verbose_name_plural = "Скидки на наборы"


class CartDiscount(BaseDiscount):
    """
    Модель скидки, применяемой к корзине в целом, с условиями по сумме и количеству товаров.

    Attributes:
        min_total_price (FloatField): Минимальная сумма корзины для применения скидки.
        max_total_price (FloatField): Максимальная сумма корзины для применения скидки.
        min_items_count (PositiveIntegerField): Минимальное количество товаров в корзине.
        max_items_count (PositiveIntegerField): Максимальное количество товаров в корзине.
    """

    min_total_price = models.FloatField(
        null=True, blank=True, verbose_name="Мин. сумма корзины"
    )
    max_total_price = models.FloatField(
        null=True, blank=True, verbose_name="Макс. сумма корзины"
    )
    min_items_count = models.PositiveIntegerField(
        null=True, blank=True, verbose_name="Мин. кол-во товаров"
    )
    max_items_count = models.PositiveIntegerField(
        null=True, blank=True, verbose_name="Макс. кол-во товаров"
    )

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "cart_discounts"
        verbose_name = "Скидка на корзину"
        verbose_name_plural = "Скидки на корзину"


class UpdateViewProduct(models.Model):
    """
    Модель, представляющая кол-во просмотров товара

    Attributes:
        product (ForeignKey): Связь с моделью Product.
        created_at (DateTimeField): Дата первого просмотра товара.
        count (IntegerField): Просмотры товара за все время.
        count_week (IntegerField): Просмотры товара за неделю.
        count_month (IntegerField): Просмотры товара за месяц.
    """

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="count_views",
        verbose_name="Продукт",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    count = models.IntegerField(
        verbose_name="Кол-во просмотров товара за всё время", default=1, blank=True
    )
    count_week = models.IntegerField(
        verbose_name="Кол-во просмотров товара за неделю", default=1, blank=True
    )
    count_month = models.IntegerField(
        verbose_name="Кол-во просмотров товара за месяц", default=1, blank=True
    )
