from csv import DictReader
from io import TextIOWrapper

from catalog.models import Category


def save_csv(model, file, encoding):
    """
    Обработка CSV файлов
        model (Model): модель для вставки в таблицу
        file(str): файл для чтения
        encoding (str): кодировка
    """
    csv_file = TextIOWrapper(file, encoding=encoding)
    reader = DictReader(csv_file)
    instances = []
    for row in reader:
        # Преобразуем категорию из строки в объект Category
        category_name = row.pop("category", None)
        if category_name:
            try:
                row["category"] = Category.objects.get(name=category_name)
            except Category.DoesNotExist:
                raise ValueError(f"Категория с именем '{category_name}' не найдена.")
        instances.append(model(**row))

    model.objects.bulk_create(instances)
    return instances
