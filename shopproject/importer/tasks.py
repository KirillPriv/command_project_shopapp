import os
import shutil
import traceback
import logging

from celery import shared_task
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from importer.models import ImportTask
from importer.utils import process_import_file

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def import_file(self, import_task_id):
    """
    Celery-задача для запуска процесса импорта файла и логирования результата.

    :param import_task_id: ID задачи импорта (ImportTask), по которому достаём нужную запись.
    :return: None
    """

    task = ImportTask.objects.get(id=import_task_id)
    full_path = os.path.join(
        settings.MEDIA_ROOT, "importer/uploads/for_import", task.file_name
    )

    with open("import_debug.txt", "a", encoding="utf-8") as f:
        f.write(f"\n[{timezone.now()}] Start task {task.id} | file: {task.file_name}\n")

    try:
        with open("import_debug.txt", "a", encoding="utf-8") as f:
            f.write("Calling process_import_file()\n")

        # Запись начала импорта во внутренний лог
        task.log += f"Начало импорта: {timezone.now()}\n"
        logger.info(f"Начало импорта: {timezone.now()}\n")

        # Основной процесс импорта: категории, товары, цены и т.д.
        log_content = process_import_file(task.file_name)
        task.log += log_content
        task.status = "SUCCESS"

        with open("import_debug.txt", "a", encoding="utf-8") as f:
            f.write(f"process_import_file returned:\n{log_content[:500]}\n")

    except Exception as e:
        # В случае ошибки пишем traceback и помечаем как FAILED
        task.log += f"\nОшибка импорта:\n{traceback.format_exc()}"
        logger.warning(f"\nОшибка импорта:\n{traceback.format_exc()}")
        task.status = "FAILED"

    finally:
        with open("import_debug.txt", "a", encoding="utf-8") as f:
            f.write(f"Final status: {task.status} | Finished: {timezone.now()}\n")

        # Записываем время завершения и сохраняем объект
        task.finished_at = timezone.now()
        task.save()

        # Перемещаем файл в нужную папку
        now_str = timezone.now().strftime("%Y-%m-%d_%H-%M-%S")
        if task.status == "SUCCESS":
            target_folder = "importer/uploads/done"
        else:
            target_folder = "importer/uploads/failed"

        dst = os.path.join(
            settings.MEDIA_ROOT, target_folder, f"{now_str}_{task.file_name}"
        )
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(full_path, dst)

        # Отправляем уведомление на почту, если указана
        if task.email_notify:
            send_mail(
                subject="Импорт завершён",
                message=f"Импорт файла: {task.file_name}\nСтатус: {task.status}\n\nЛог:\n{task.log[:500]}...",
                from_email="admin@shopproject.local",
                recipient_list=[task.email_notify],
                fail_silently=True,
            )
