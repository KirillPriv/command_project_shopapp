from django.contrib import admin

# Register your models here.
from importer.models import ImportTask
from importer.tasks import import_file


@admin.register(ImportTask)
class ImportTaskAdmin(admin.ModelAdmin):

    list_display = ("file_name", "status", "created_at", "finished_at")
    readonly_fields = ("status", "created_at", "finished_at", "log")

    def save_model(self, request, obj, form, change):
        """
        Переопределение метода сохранения модели:
        - При первом сохранении (obj.pk ещё нет), назначает:
            - пользователя, загрузившего файл;
            - имя файла по загруженному;
            - сохраняет объект;
            - запускает задачу импорта в фоновом режиме через Celery.
        - Если объект уже существует (изменение), просто сохраняет его.
        """
        if not obj.pk:
            obj.uploaded_by = request.user
            obj.file_name = obj.upload.name
            super().save_model(request, obj, form, change)
            try:
                import_file.delay(obj.id)
            except Exception as e:
                # fallback: выполнить задачу синхронно
                import_file.run(obj.id)
                self.message_user(
                    request,
                    f"Celery недоступен, задача выполнена синхронно. Ошибка: {e}",
                    level="WARNING",
                )
        else:
            super().save_model(request, obj, form, change)
