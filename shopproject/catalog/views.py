from django.conf import settings
from django.core.cache import cache
from django.db.models import Avg, Count, F, IntegerField, Min, OuterRef, Q, Subquery
from django.db.models.functions import Coalesce
from django.http import HttpResponseRedirect
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)
from product.models import Product, UpdateViewProduct

from .forms import CatalogFilterForm
from .models import Category
from .utils import clear_category_cache, get_active_categories

import logging

logger = logging.getLogger(__name__)


class CategoryListView(ListView):
    """Класс для отображения списка категорий"""

    template_name = "catalog/category_list.html"
    context_object_name = "categories"

    def get_queryset(self):
        return get_active_categories()


class CategoryDetailsView(DetailView):
    """Класс для получения деталей категории"""

    template_name = "catalog/category_details.html"
    model = Category
    context_object_name = "category"


class CategoryCreateView(CreateView):
    """Класс для создания категории"""

    template_name = "catalog/category_form.html"
    model = Category
    fields = ["name", "image", "is_active"]
    clear_category_cache()
    success_url = reverse_lazy("catalog:category_list")


class CategoryUpdateView(UpdateView):
    """Класс для обновления категории"""

    template_name = "catalog/category_form.html"
    model = Category
    fields = ["name", "image", "is_active"]
    clear_category_cache()
    success_url = reverse_lazy("catalog:category_list")


class CategoryDeleteView(DeleteView):
    """Класс для удаления категории"""

    template_name = "catalog/category_confirm_delete.html"
    model = Category
    clear_category_cache()
    success_url = reverse_lazy("catalog:category_list")

    def form_valid(self, form):
        """Метод, для того чтобы сделать категорию не активной"""
        success_url = self.get_success_url()
        self.object.is_active = False
        self.object.save()
        return HttpResponseRedirect(success_url)


class ProductCatalogView(ListView):
    """
    Представление для отображения каталога товаров с возможностью фильтрации, сортировки и постраничной навигации.

    Отображаются только активные товары. Поддерживается фильтрация по:
        - названию (вхождение в название или описание),
        - бренду,
        - продавцу,
        - диапазону цен.

    Поддерживаемые типы сортировки:
        - по возрастанию/убыванию средней цены,
        - по количеству отзывов,
        - по новизне (дате создания).

    В шаблон передаётся также форма фильтрации (`filter_form`) и список товаров (`products`).
    """

    model = Product
    template_name = "catalog/catalog_list.html"
    context_object_name = "products"
    paginate_by = 8

    def get_queryset(self):
        """
        Получает и фильтрует список товаров на основе GET-параметров из формы фильтрации.
        Возвращает QuerySet с аннотированными товарами, отсортированный согласно параметрам.
        """
        cache_key = f"catalog_queryset:{self.request.GET.urlencode()}"
        cached_qs = cache.get(cache_key)
        if cached_qs:
            return cached_qs

        # Базовый фильтр только активных товаров
        queryset = Product.objects.filter(is_active=True).order_by("id")

        # Аннотация ДО фильтрации по цене
        queryset = queryset.annotate(
            min_price=Min("prices__price"),
            avg_price=Avg("prices__price"),
            seller_count=Count("prices__seller", distinct=True),
            review_count=Count("prices__review", distinct=True),
            popularity=Coalesce(
                Subquery(
                    UpdateViewProduct.objects.filter(product=OuterRef("pk")).values(
                        "count_week"
                    )[:1]
                ),
                0,
                output_field=IntegerField(),
            ),
        )

        form = CatalogFilterForm(self.request.GET)
        if form.is_valid():
            name = form.cleaned_data.get("name")
            brand = form.cleaned_data.get("brand")
            seller = form.cleaned_data.get("seller")
            price_min = form.cleaned_data.get("price_min")
            price_max = form.cleaned_data.get("price_max")
            category = form.cleaned_data.get("category")
            in_stock = form.cleaned_data.get("in_stock")
            free_shipping = form.cleaned_data.get("free_shipping")

            if name:
                queryset = queryset.filter(
                    Q(name__icontains=name) | Q(description__icontains=name)
                )
            if brand:
                queryset = queryset.filter(brand__in=brand)
            if seller:
                queryset = queryset.filter(prices__seller__in=seller)
            if price_min is not None:
                queryset = queryset.filter(
                    min_price__gte=price_min
                )  # по аннотированной мин. цене
            if price_max is not None:
                queryset = queryset.filter(
                    min_price__lte=price_max
                )  # по аннотированной макс. цене
            if category:
                queryset = queryset.filter(category=category)
            if in_stock:
                queryset = queryset.filter(prices__stock__gt=0).distinct()
            # if free_shipping:
            #     queryset = queryset.filter(prices__delivery_price=0).distinct()

            # Обработка boolean характеристик
            for field_name, value in form.cleaned_data.items():
                if field_name.startswith("bool_attr_") and value in ["yes", "no"]:
                    attribute_id = int(field_name.split("_")[-1])
                    bool_value = value == "yes"
                    queryset = queryset.filter(
                        attribute_values__attribute_id=attribute_id,
                        attribute_values__value_bool=bool_value,
                    )

        # Сортировка
        sort = self.request.GET.get("sort")
        if sort == "price_asc":
            queryset = queryset.order_by("avg_price")
        elif sort == "price_desc":
            queryset = queryset.order_by("-avg_price")
        elif sort == "reviews":
            queryset = queryset.order_by("-review_count")
        elif sort == "newest":
            queryset = queryset.order_by("-created_at")
        elif sort == "popularity":
            queryset = queryset.order_by("-popularity")

        cache.set(cache_key, queryset, timeout=settings.CACHE_TIME)

        # Добавляем ключ в трекер это будет сохранять все созданные кэш-ключи в отдельный набор catalog_cache_keys.
        key_tracker = cache.get("catalog_cache_keys", [])
        if cache_key not in key_tracker:
            logger.info(f">>>>>>>Кэшируем: {cache_key}")
            key_tracker.append(cache_key)
        cache.set("catalog_cache_keys", key_tracker, timeout=None)
        logger.info(f">>>>>>Кэшируем список ключей: {key_tracker}")
        return queryset

    def get_context_data(self, **kwargs):
        """
        Добавляет в контекст форму фильтрации.

        :param kwargs: Дополнительные параметры.
        :return: Контекст с добавленной формой фильтрации.
        """
        context = super().get_context_data(**kwargs)
        context["filter_form"] = CatalogFilterForm(self.request.GET or None)
        context["selected_sellers"] = self.request.GET.getlist("seller")
        return context
