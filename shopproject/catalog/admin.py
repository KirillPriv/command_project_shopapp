from core.admin_mixins import ExportAsCSVMixin
from core.common import save_csv
from core.forms import CSVImportForm
from django.contrib import admin, messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import path

from .models import Category
from .utils import clear_category_cache


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin, ExportAsCSVMixin):
    """
    Административная панель для модели Category.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке категорий.
        search_fields (tuple): Поля, доступные для поиска.
        list_filter (tuple): Фильтры для списка категорий.
        actions (list): список действий с категориями
    """

    list_display: tuple[str] = ("name", "is_active")
    search_fields: tuple[str] = ("name",)
    list_filter: tuple[str] = ("is_active",)
    change_list_template = "catalog/catalog_change_list.html"
    actions = ["export_csv"]

    def import_csv(self, request: HttpRequest) -> HttpResponse:
        """
        Метод импортирования данных в формате csv
        request (HttpRequest): запрос
        """
        if request.method == "GET":
            form = CSVImportForm()
            context = {
                "form": form,
            }
            return render(request, "admin/csv_form.html", context)

        form = CSVImportForm(request.POST, request.FILES)
        if not form.is_valid():
            context = {
                "form": form,
            }
            return render(request, "admin/csv_form.html", context, status=400)

        save_csv(
            model=Category,
            file=form.files["csv_file"].file,
            encoding=request.encoding,
        )

        self.message_user(request, "Data from CSV was imported")
        return redirect("..")  # возвращаемся на страницу выше

    def get_urls(self):
        """Добавляем URL для кнопки сброса кеша"""
        urls = super().get_urls()
        custom_urls = [
            path(
                "clear-cache/",
                self.admin_site.admin_view(self.clear_cache),
                name="clear_category_cache",
            ),
            path(
                "import-categories-csv/", self.import_csv, name="import_categories_csv"
            ),
        ]
        return custom_urls + urls

    def clear_cache(self, request):
        """Обработчик сброса кеша"""
        clear_category_cache()
        self.message_user(request, "Кеш категорий успешно сброшен!", messages.SUCCESS)
        return redirect("..")

    def save_model(self, request, obj, form, change):
        """Сбрасываем кеш при сохранении"""
        super().save_model(request, obj, form, change)
        clear_category_cache()

    def delete_model(self, request, obj):
        """Делаем категорию неактивной вместо удаления и сбрасываем кеш"""
        obj.is_active = False
        obj.save()
        clear_category_cache()
