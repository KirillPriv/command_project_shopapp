from catalog.utils import clear_catalog_cache
from core.admin_mixins import ExportAsCSVMixin
from core.common import save_csv
from core.forms import CSVImportForm
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from django.http import HttpRequest, HttpResponse
from django.shortcuts import redirect, render
from django.urls import path

from .models import (
    BundleDiscount,
    CartDiscount,
    Product,
    ProductAttribute,
    ProductAttributeValue,
    ProductDiscount,
    ProductPrice,
    Review,
    UpdateViewProduct,
    ViewedProduct,
)
from .utils import clear_top_product_cache

User = get_user_model()


def is_superuser(request):
    return request.user.is_superuser


def is_seller(request):
    return hasattr(request.user, "profile") and request.user.profile.roles == "seller"


class SellerRestrictedAdmin(admin.ModelAdmin):
    """Базовый класс для моделей с ограничением по продавцам"""

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if not is_superuser(request) and is_seller(request):
            return self.filter_for_seller(qs, request.user)
        return qs

    def filter_for_seller(self, queryset, user):
        """Фильтрация queryset для продавца (может быть переопределена)"""
        return queryset.filter(seller=user)

    def has_change_permission(self, request, obj=None):
        if is_superuser(request):
            return True
        if obj and is_seller(request):
            return obj.seller == request.user
        return False

    def has_delete_permission(self, request, obj=None):
        return self.has_change_permission(request, obj)

    def save_model(self, request, obj, form, change):
        if not change and is_seller(request) and hasattr(obj, "seller"):
            obj.seller = request.user
        super().save_model(request, obj, form, change)


class ProductPriceInline(admin.TabularInline):
    model = ProductPrice
    extra = 1
    fields = ("seller", "price", "stock", "is_active")
    readonly_fields = ("updated_at",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin, ExportAsCSVMixin):
    """
    Административная панель для модели Product.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке продуктов.
        list_filter (tuple): Фильтры для списка продуктов.
        search_fields (tuple): Поля, доступные для поиска.
        readonly_fields (tuple): Поля, доступные только для чтения.
        ordering (tuple): Порядок сортировки записей.
        actions (list): Список действий с товарами
    """

    actions = ["export_csv", "clear_cache"]
    list_display = (
        "name",
        "brand",
        "category",
        "get_sellers",
        "is_active",
        "created_at",
    )
    list_filter = ("category", "is_active", "created_at")
    search_fields = ("name", "brand", "description")
    readonly_fields = ("created_at",)
    ordering = ("-created_at",)
    inlines = [ProductPriceInline]
    change_list_template = "product/admin/add_button.html"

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
            model=Product,
            file=form.files["csv_file"].file,
            encoding=request.encoding,
        )

        self.message_user(request, "Data from CSV was imported")
        return redirect("..")  # во

    def get_urls(self):
        """Добавляем URL для кнопки сброса кэша топ товаров"""
        urls = super().get_urls()
        custom_urls = [
            path(
                "clear-cache-top-products/",
                self.admin_site.admin_view(self.clear_cache_top),
                name="clear_cache_top_products",
            ),
            path(
                "import-products-csv/",
                self.import_csv,
                name="import_products_csv",
            ),
        ]
        return custom_urls + urls

    def clear_cache_top(self, request):
        """Обработчик сброса кеша"""
        clear_top_product_cache()
        self.message_user(request, "Кэш ТОП товаров успешно сброшен!", messages.SUCCESS)
        return redirect("..")

    def get_sellers(self, obj):
        """Отображает всех продавцов товара"""
        sellers = {price.seller for price in obj.prices.all()}
        return ", ".join(f"{s.profile.shop_name or s.email}" for s in sellers)

    get_sellers.short_description = "Продавцы"
    get_sellers.admin_order_field = "prices__seller"

    def save_model(self, request, obj, form, change):
        clear_catalog_cache()  # сброс кеша при сохранении
        clear_top_product_cache()
        super().save_model(request, obj, form, change)

    def delete_model(self, request, obj):
        clear_catalog_cache()  # сброс кеша при удалении
        clear_top_product_cache()
        super().delete_model(request, obj)

    @admin.action(description="Очистить кэш каталога")
    def clear_cache(self, request, queryset):
        clear_catalog_cache()
        self.message_user(request, "Кэш каталога успешно очищен.")


@admin.register(ProductPrice)
class ProductPriceAdmin(admin.ModelAdmin, ExportAsCSVMixin):
    """
    Административная панель для модели ProductPrice.
    """

    list_display = ("product", "seller_display", "price", "stock", "is_active")
    list_filter = ("product__category", "is_active")
    search_fields = ("product__name", "seller__email", "seller__profile__shop_name")
    raw_id_fields = ("product",)
    actions = ["export_csv"]

    def seller_display(self, obj):
        """Форматированное отображение продавца"""
        profile = obj.seller.profile
        return (
            f"{profile.shop_name} ({obj.seller.email})"
            if profile.shop_name
            else obj.seller.email
        )

    seller_display.short_description = "Продавец"
    seller_display.admin_order_field = "seller__email"


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """
    Административная панель для модели Review.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке отзывов.
        list_filter (tuple): Фильтры для списка отзывов.
        search_fields (tuple): Поля, доступные для поиска.
        readonly_fields (tuple): Поля, доступные только для чтения.
        ordering (tuple): Порядок сортировки записей.
    """

    list_display: tuple[str] = ("user", "product_price", "rating", "created_at")
    list_filter: tuple[str] = ("user", "product_price", "rating", "created_at")
    search_fields: tuple[str] = ("text",)
    readonly_fields: tuple[str] = ("created_at",)
    ordering: tuple[str] = ("-created_at",)


@admin.register(ProductAttribute)
class ProductAttributeAdmin(admin.ModelAdmin):
    """
    Административная панель для модели ProductAttribute.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке характеристик.
        search_fields (tuple): Поля, доступные для поиска.
        ordering (tuple): Порядок сортировки записей.
    """

    list_display: tuple[str] = ("name", "unit")
    search_fields: tuple[str] = ("name",)
    ordering: tuple[str] = ("name",)


@admin.register(ProductAttributeValue)
class ProductAttributeValueAdmin(admin.ModelAdmin):
    """
    Административная панель для модели ProductAttributeValue.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке значений характеристик.
        list_filter (tuple): Фильтры для списка.
        search_fields (tuple): Поля, доступные для поиска.
        ordering (tuple): Порядок сортировки записей.
    """

    list_display: tuple[str] = ("product", "attribute", "value", "value_bool")
    list_filter: tuple[str] = ("attribute",)
    search_fields: tuple[str] = ("value",)
    ordering: tuple[str] = ("product", "attribute")


@admin.register(ViewedProduct)
class ViewedProductAdmin(admin.ModelAdmin):
    """
    Административная панель для модели ViewedProductAdmin.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке значений характеристик.
        list_filter (tuple): Фильтры для списка.
        ordering (tuple): Порядок сортировки записей.
    """

    list_display: tuple[str] = (
        "user",
        "product",
        "viewed_at",
    )
    list_filter: tuple[str] = ("viewed_at", "user")
    ordering: tuple[str] = ("-viewed_at",)


class BaseDiscountAdmin(admin.ModelAdmin):
    """
    Базовый класс админки для моделей скидок.

    Attributes:
        list_display (tuple): Поля, отображаемые в списке объектов.
        list_filter (tuple): Поля, по которым можно фильтровать список.
        search_fields (tuple): Поля, по которым осуществляется поиск.
        ordering (tuple): Порядок сортировки объектов в списке.
    """

    list_display = (
        "title",
        "discount_type",
        "value",
        "is_active",
        "start_date",
        "end_date",
    )
    list_filter = ("is_active", "discount_type", "start_date")
    search_fields = ("title", "description")


@admin.register(ProductDiscount)
class ProductDiscountAdmin(BaseDiscountAdmin):
    """
    Админка для скидок, применяемых к продуктам и категориям.

    Attributes:
        filter_horizontal (tuple): Поля ManyToMany, отображаемые с горизонтальным фильтром.
    """

    filter_horizontal = ("products", "categories")


@admin.register(BundleDiscount)
class BundleDiscountAdmin(BaseDiscountAdmin):
    """
    Админка для скидок на наборы товаров (Bundle).

    Attributes:
        filter_horizontal (tuple): Поля ManyToMany для выбора продуктов и категорий в двух группах.
        fieldsets (tuple): Разделы формы админки для логической группировки полей.
    """

    filter_horizontal = (
        "group1_products",
        "group1_categories",
        "group2_products",
        "group2_categories",
    )
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "description",
                    "discount_type",
                    "value",
                    "is_active",
                )
            },
        ),
        ("Группа 1", {"fields": ("group1_products", "group1_categories")}),
        ("Группа 2", {"fields": ("group2_products", "group2_categories")}),
        ("Даты", {"fields": ("start_date", "end_date")}),
    )


@admin.register(CartDiscount)
class CartDiscountAdmin(BaseDiscountAdmin):
    """
    Админка для скидок, применяемых к корзине в целом.

    Attributes:
        fieldsets (tuple): Разделы формы админки для логической группировки полей, включая условия по корзине.
    """

    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "description",
                    "discount_type",
                    "value",
                    "is_active",
                )
            },
        ),
        (
            "Условия по корзине",
            {
                "fields": (
                    "min_total_price",
                    "max_total_price",
                    "min_items_count",
                    "max_items_count",
                )
            },
        ),
        ("Даты", {"fields": ("start_date", "end_date")}),
    )


@admin.register(UpdateViewProduct)
class UpdateViewProductAdmin(admin.ModelAdmin):
    """
    Административная панель для модели UpdateViewProduct.

    Attributes:
        product (ForeignKey): Связь с моделью Product.
        created_at (DateTimeField): Дата первого просмотра товара.
        count (IntegerField): Просмотры товара за все время.
        count_week (IntegerField): Просмотры товара за неделю.
        count_month (IntegerField): Просмотры товара за месяц.
    """

    list_display = ("product", "created_at", "count", "count_week", "count_month")
    list_filter = ("count", "count_week", "count_month")
    raw_id_fields = ("product",)
