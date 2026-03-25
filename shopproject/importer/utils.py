import json
import os
import logging
from decimal import Decimal, InvalidOperation

from catalog.models import Category
from django.conf import settings
from django.contrib.auth import get_user_model
from product.models import Product, ProductPrice

from catalog.utils import clear_catalog_queryset_cache
from django.core.cache import cache

User = get_user_model()

logger = logging.getLogger(__name__)


def process_import_file(file_name: str) -> str:
    """
    Обрабатывает импорт товаров из JSON-файла:
    - Читает данные из файла
    - Создает категории, продукты и связанные цены от продавцов
    - Логирует результаты
    - Перемещает файл в папку "done"

    :param file_name: Название JSON-файла, находящегося в папке 'for_import'
    :return: Строка с логом результатов импорта
    """

    # Полный путь до файла, который нужно обработать
    full_path = os.path.join(
        settings.MEDIA_ROOT, "importer/uploads/for_import", file_name
    )
    log = f"Обработка файла: {file_name}\n"
    logger.info(f"Обработка файла: {file_name}\n")

    try:
        with open("import_debug.txt", "a", encoding="utf-8") as f:
            f.write("Начало process_import_file\n")

        # Загрузка и разбор содержимого JSON-файла
        with open(full_path, "r", encoding="utf-8") as f:
            data = json.load(f)

        for item in data:
            try:
                # Получаем или создаем категорию
                category, _ = Category.objects.get_or_create(name=item["category"])

                # Получаем или создаем продукт
                product, created = Product.objects.get_or_create(
                    name=item["name"],
                    defaults={
                        "description": item["description"],
                        "brand": item["brand"],
                        "category": category,
                        "is_active": item.get("is_active", False),
                    },
                )
                clear_product_cache(product)
                logger.info(f"<<<<<<< Очистка кэша вручную для Product {product.id}")

                if created:
                    log += f"Создан продукт: {product.name}\n"
                    logger.info(f"Создан продукт: {product.name}\n")
                else:
                    log += f"Продукт уже существует: {product.name}\n"
                    logger.warning(f"Продукт уже существует: {product.name}\n")

                # Добавляем цены от продавцов (может быть несколько продавцов на товар)
                for price_info in item.get("prices", []):
                    try:
                        seller = User.objects.get(email=price_info["seller"])
                        raw_price = price_info["price"]
                        try:
                            price = Decimal(str(raw_price))
                            if price >= Decimal("100000000.00"):
                                log += f"Цена слишком большая: {price}, пропускаем\n"
                                logger.info(f"Цена слишком большая: {price}, пропускаем\n")
                                continue
                        except (InvalidOperation, TypeError, ValueError):
                            log += f"Неверная цена: {raw_price}, пропускаем\n"
                            logger.warning(f"Неверная цена: {raw_price}, пропускаем\n")
                            continue  # или price = Decimal("0.00")

                        ProductPrice.objects.create(
                            product=product,
                            seller=seller,
                            price=price,
                            stock=price_info["stock"],
                            is_active=price_info.get("is_active", False),
                        )
                        clear_product_cache(product)
                        logger.info(f">>>>>>> Очистка кэша вручную для Product {product.id}")

                        log += f"Добавлена цена от {seller.email}: {price_info['price']}₽ (stock: {price_info['stock']})\n"
                        logger.info(
                            f"Добавлена цена от {seller.email}: {price_info['price']}₽ (stock: {price_info['stock']})\n"
                        )
                    except Exception as e:
                        log += f"Ошибка при добавлении цены от продавца: {e}\n"
                        logger.warning(f"Ошибка при добавлении цены от продавца: {e}\n")

            except Exception as e:
                log += f"Ошибка при обработке товара: {e}\n"
                logger.warning(f"Ошибка при обработке товара: {e}\n")

        log += f"Импорт завершен. Всего товаров: {len(data)}\n"
        logger.info(f"Импорт завершен. Всего товаров: {len(data)}\n")

    except Exception as e:
        with open("import_debug.txt", "a", encoding="utf-8") as f:
            f.write("Ошибка в process_import_file: " + str(e) + "\n")
            import traceback
            f.write(traceback.format_exc() + "\n")

        log += f"Ошибка при открытии или парсинге файла: {str(e)}\n"
        logger.warning(f"Ошибка при открытии или парсинге файла: {str(e)}\n")
        raise e

    with open("import_debug.txt", "a", encoding="utf-8") as f:
        f.write("Конец process_import_file\n")
    return log


def clear_product_cache(product):
    cache.delete(f"product_details_{product.id}")
    clear_catalog_queryset_cache()
