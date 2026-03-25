from django.db import models


class Category(models.Model):
    """
    Модель, представляющая категорию продукта.

    Attributes:
        name (CharField): Название категории (максимальная длина - 100 символов).
        image (ImageField): Изображение категории.
        is_active (BooleanField): Флаг активности категории.
    """

    name: str = models.CharField(max_length=100)
    image: str | None = models.ImageField(
        upload_to="category_images/", blank=True, null=True
    )
    is_active: bool = models.BooleanField(default=True)

    class Meta:
        """
        Метаданные модели.

        Attributes:
            db_table: Название таблицы в базе данных.
            verbose_name: Имя модели в единственном числе.
            verbose_name_plural: Имя модели во множественном числе.
        """

        db_table = "categories"
        verbose_name = "Category"
        verbose_name_plural = "Categories"

    def __str__(self) -> str:
        """
        Возвращает строковое представление объекта (название категории).
        """
        return self.name
