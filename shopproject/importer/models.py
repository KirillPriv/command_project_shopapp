from django.conf import settings
from django.db import models


# Create your models here.
class ImportTask(models.Model):
    """
    Модель для представления задачи импорта товаров.

    Attributes:
        uploaded_by (User): Пользователь, загрузивший файл.
        file_name (str): Имя файла, подлежащего импорту.
        upload (File): Загруженный файл, сохраняется в указанную директорию.
        email_notify (str | None): Email для уведомления после завершения импорта.
        status (str): Текущий статус импорта (в процессе, успешно, с ошибкой).
        created_at (datetime): Дата и время создания записи.
        finished_at (datetime | None): Время завершения импорта.
        log (str): Лог действий и ошибок, возникших при импорте.
    """

    STATUS_CHOICES = [
        ("PENDING", "В процессе"),
        ("SUCCESS", "Успешно"),
        ("FAILED", "С ошибкой"),
    ]

    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="uploaded_files",
    )
    file_name = models.CharField(max_length=255)
    upload = models.FileField(upload_to="importer/uploads/for_import/")
    email_notify = models.EmailField(blank=True, null=True)  # 🔔
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    log = models.TextField(blank=True)

    class Meta:
        verbose_name = "Import Task"
        verbose_name_plural = "Import Tasks"

    def __str__(self) -> str:
        """
        Возвращает строковое представление задачи импорта.
        """
        return f"{self.file_name} — {self.status}"
