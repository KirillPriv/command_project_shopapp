import os

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from importer.models import ImportTask
from importer.tasks import import_file


class Command(BaseCommand):
    """
    Команда Django для запуска импорта товаров из JSON/XML файлов.
    Импорт выполняется в фоновом режиме через Celery.
    """

    help = "Импорт товаров из JSON/XML. Можно указать --file"

    def add_arguments(self, parser):
        """
        Добавляет пользовательский аргумент --file для указания имени конкретного файла.
        """
        parser.add_argument("--file", type=str, help="Имя файла")

    def handle(self, *args, **options):
        """
        Выполняет команду импорта:
        - Проверяет, есть ли незавершённые импорты;
        - Сканирует директорию с файлами;
        - Создаёт ImportTask и запускает задачу импорта через Celery.
        """

        # Проверка на незавершённый импорт
        if ImportTask.objects.filter(status="PENDING").exists():
            raise CommandError("Предыдущий импорт ещё не завершён.")

        # Определяем путь к директории с файлами
        dir_path = os.path.join(settings.BASE_DIR, "importer", "uploads", "for_import")

        # Определяем список файлов для импорта
        files = [options["file"]] if options["file"] else os.listdir(dir_path)

        # Создаём задачу и отправляем в очередь Celery
        for file in files:
            task = ImportTask.objects.create(file_name=file)
            try:
                import_file.delay(task.id)
            except Exception:
                import_file.run(task.id)
            self.stdout.write(self.style.SUCCESS(f"Импорт запущен для: {file}"))
