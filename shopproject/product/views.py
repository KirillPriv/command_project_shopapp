import copy
import datetime
import logging

import pytz
from account.models import Profile
from core.models import SiteSetting
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.cache import cache
from django.db.models import Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.utils.timezone import now
from django.views import View
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    TemplateView,
    UpdateView,
)

from shopproject.settings.components.common import CACHE_TIME

from .forms import ProductPriceForm, ReviewForm
from .models import (
    BundleDiscount,
    CartDiscount,
    Product,
    ProductAttributeValue,
    ProductDiscount,
    ProductPrice,
    Review,
    UpdateViewProduct,
    ViewedProduct,
)
from .services.comparison_service import ComparisonService
from .services.viewed_product_service import ViewedProductService
from .utils import clear_top_product_cache

logger = logging.getLogger(__name__)


class ProductReviewView(View):
    """
    Управление отзывами: отображение, добавление, подгрузка.
    Используется отдельно от логики отображения карточки товара.
    """

    template_name = "product/components/reviews_block.html"
    paginate_by = 5

    def get(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)

        # Получаем все ProductPrice для этого товара
        product_prices = ProductPrice.objects.filter(product=product)
        reviews = Review.objects.filter(product_price__in=product_prices).order_by(
            "-created_at"
        )[: self.paginate_by]
        review_count = Review.objects.filter(product_price__in=product_prices).count()
        form = ReviewForm(product=product)

        return render(
            request,
            self.template_name,
            {
                "product": product,
                "reviews": reviews,
                "form": form,
                "review_count": review_count,
                "show_load_more": review_count > self.paginate_by,
            },
        )

    def post(self, request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        form = ReviewForm(request.POST, product=product)

        if form.is_valid():
            product_price = form.cleaned_data["product_price"]
            Review.objects.create(
                user=request.user,
                product_price=product_price,
                text=form.cleaned_data["text"],
                rating=form.cleaned_data["rating"],
            )
            return redirect("product:product_reviews", product_id=product.id)

        # Повторяем логику get, но с ошибками формы
        product_prices = ProductPrice.objects.filter(product=product)
        reviews = Review.objects.filter(product_price__in=product_prices).order_by(
            "-created_at"
        )[: self.paginate_by]
        review_count = Review.objects.filter(product_price__in=product_prices).count()

        return render(
            request,
            self.template_name,
            {
                "product": product,
                "reviews": reviews,
                "form": form,
                "review_count": review_count,
                "show_load_more": review_count > self.paginate_by,
            },
        )


class ProductReviewAjaxLoadView(View):
    """
    Подгрузка отзывов через AJAX.
    """

    @staticmethod
    def get(request, product_id):
        product = get_object_or_404(Product, pk=product_id)
        product_prices = ProductPrice.objects.filter(product=product)
        offset = int(request.GET.get("offset", 0))
        limit = 5

        reviews = Review.objects.filter(product_price__in=product_prices).order_by(
            "-created_at"
        )[offset : offset + limit]
        review_count = Review.objects.filter(product_price__in=product_prices).count()

        data = [
            {
                "user": (
                    r.user.profile.full_name
                    if hasattr(r.user, "profile") and r.user.profile.full_name
                    else r.user.email
                ),
                "date": r.created_at.strftime("%d.%m.%Y %H:%M"),
                "text": r.text,
                "product": r.product_price.product.name,
                "seller": r.product_price.seller.profile.shop_name
                or r.product_price.seller.profile.user.email,
            }
            for r in reviews
        ]

        return JsonResponse(
            {"reviews": data, "has_more": review_count > offset + limit}
        )


class ProductDetailsView(DetailView):
    """
    Детальная страница товара
    """

    template_name = "product/components/product_details.html"
    model = Product
    context_object_name = "product"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = self.object

        self.add_to_viewed_products(product)
        cache_timeout = CACHE_TIME
        cache_key = f"product_details_{product.id}"
        cached_context = cache.get(cache_key)
        if cached_context:
            cached_data = copy.deepcopy(cached_context)
            context.update(cached_data)
        else:
            product_prices = ProductPrice.objects.filter(product=product)
            reviews = Review.objects.filter(product_price__product=product)

            average_price = self.get_average_price(product_prices)

            data = {
                "product_prices": product_prices,
                "reviews": reviews.order_by("-created_at")[:5],
                "average_price": average_price,
                "review_count": reviews.count(),
                "show_load_more": reviews.count() > 5,
            }

            context.update(data)

            cache.set(cache_key, data, cache_timeout)

        context["form"] = ReviewForm()

        return context

    def get_average_price(self, product_prices):
        prices = [pp.price for pp in product_prices]
        return sum(prices) / len(prices) if prices else 0

    @method_decorator(login_required)
    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        form = ReviewForm(request.POST)

        if form.is_valid():
            review = form.save(commit=False)
            review.user = request.user
            review.save()
            cache_key = f"product_details_{self.object.id}"
            cache.delete(cache_key)
            return redirect(self.request.path)
        else:
            context = self.get_context_data()
            context["form"] = form
            return self.render_to_response(context)

    def add_to_viewed_products(self, product):
        """
        Добавляет товар в список просмотренных,
        и увеличивает кол-во просмотров.
        При просмотре одного и того же пользователя, предусмотрена проверка - счетчики увеличиваются,
        только если пользователь не заходил на страницу товара в ближайшие 24 часа.
        Если пользователь не авторизован - то счетчики не увеличиваются.
        """
        user = self.request.user
        if user.is_authenticated:
            viewed_product = ViewedProduct.objects.filter(
                user=user, product=product
            ).first()
            if viewed_product:
                viewed_product.viewed_at = timezone.now()
                viewed_product.save()
            else:
                ViewedProduct.objects.create(user=user, product=product)

            update_product = UpdateViewProduct.objects.filter(product=product).first()

            def increment_count(up_p):
                """Метод, увеличивает счетчики для экземпляра класса 'UpdateViewProduct'"""
                up_p.count += 1
                up_p.count_week += 1
                up_p.count_month += 1
                up_p.save()

            if update_product and not viewed_product:
                increment_count(update_product)
            elif update_product and viewed_product:
                today = datetime.datetime.now().replace(tzinfo=pytz.utc)
                viewed_at_product_plus_24_hour = (
                    viewed_product.viewed_at + datetime.timedelta(hours=24)
                )
                if today > viewed_at_product_plus_24_hour:
                    increment_count(update_product)
            else:
                UpdateViewProduct.objects.create(product=product)


class SellerDetailView(DetailView):
    """
    Детальная страница продавца
    """

    model = Profile
    template_name = "product/components/seller_detail.html"
    context_object_name = "seller_profile"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        seller = self.object

        profile_cache_key = f"seller_profile_{seller.id}"
        top_products_cache_key = f"seller_top_products_{seller.id}"

        profile_cache_timeout = int(SiteSetting.get("seller_info_cache_timeout", 86400))
        top_products_cache_timeout = int(
            SiteSetting.get("seller_top_cache_timeout", 3600)
        )

        cached_profile = cache.get(profile_cache_key)
        if cached_profile:
            context["cached_profile"] = copy.deepcopy(cached_profile)
        else:
            cached_data = {
                "shop_name": seller.shop_name,
                "description": seller.shop_description,
                "avatar": seller.avatar.url if seller.avatar else None,
                "full_name": seller.full_name,
                "address": seller.address,
                "created_at": seller.created_at,
            }
            context["cached_profile"] = cached_data
            cache.set(profile_cache_key, cached_data, profile_cache_timeout)

        top_limit = int(SiteSetting.get("seller_top_limit", 5))
        top_products = (
            ProductPrice.objects.filter(
                seller=seller.user, is_active=True, product__is_active=True
            )
            .select_related("product")
            .annotate(views_count=Count("product__viewedproduct"))
            .order_by("-views_count")[:top_limit]
        )

        context["top_products"] = top_products
        cache.set(top_products_cache_key, top_products, top_products_cache_timeout)


class ProductPriceCreateView(LoginRequiredMixin, CreateView):
    """Управлением созданием товара в личном кабинете продавца"""

    model = ProductPrice
    form_class = ProductPriceForm
    template_name = "product/components/price_form.html"
    success_url = reverse_lazy("account:seller_dashboard")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user
        logger.debug(
            f"Передаём пользователя в форму: {self.request.user} (ID: {self.request.user.id})"
        )
        return kwargs

    def form_valid(self, form):
        logger.debug("Начало form_valid")
        logger.debug(f"Данные формы: {form.cleaned_data}")

        product_price = form.save(commit=False)
        product_price.seller = self.request.user

        product = form.cleaned_data["product"]
        if not product:
            logger.debug("Создаём новый товар")
            new_product = Product.objects.create(
                name=form.cleaned_data["new_product_name"],
                description=form.cleaned_data["new_product_description"],
                category=form.cleaned_data["category"],
                brand=form.cleaned_data["new_product_brand"],
                image=form.cleaned_data["new_product_image"],
            )
            product_price.product = new_product
        logger.debug("Сохранение формы...")
        logger.debug(
            f"Продавец установлен: {product_price.seller} (ID: {product_price.seller.id})"
        )

        product_price.save()
        clear_top_product_cache()

        self.object = product_price

        messages.success(self.request, "Товар успешно добавлен")
        messages.success(self.request, "Товар успешно добавлен")
        return redirect(self.get_success_url())


class ProductPriceUpdateView(LoginRequiredMixin, UpdateView):
    """Управление изменением товара в личном кабинете"""

    model = ProductPrice
    form_class = ProductPriceForm
    template_name = "product/components/price_form.html"
    success_url = reverse_lazy("account:seller_dashboard")

    def get_queryset(self):
        clear_top_product_cache()
        return ProductPrice.objects.filter(seller=self.request.user)

    def form_valid(self, form):
        clear_top_product_cache()
        return super().form_valid(form)


class ProductPriceDeleteView(LoginRequiredMixin, DeleteView):
    """Управление удалением товара в личном кабинете"""

    model = ProductPrice
    success_url = reverse_lazy("account:seller_dashboard")

    def get_queryset(self):
        # Только свои записи
        return ProductPrice.objects.filter(seller=self.request.user)

    def delete(self, request, *args, **kwargs):
        try:
            self.object = self.get_object()
        except Http404:
            messages.error(request, "Вы не можете удалить этот товар.")
            return redirect(self.success_url)
        clear_top_product_cache()
        messages.success(request, "Товар удалён из вашего ассортимента")
        return super().delete(request, *args, **kwargs)


def add_to_comparison(request, product_id):
    """Добавляет товар в список сравнения."""

    comparison_service = ComparisonService(request)
    comparison_service.add_product(product_id)
    return redirect("product:product_detail_view", pk=product_id)


def remove_from_comparison(request, product_id):
    """Убирает товар из списка сравнения."""

    comparison_service = ComparisonService(request)
    comparison_service.remove_product(product_id)
    return redirect("product:comparison_view")


class ComparisonView(TemplateView):
    template_name = "product/components/comparison.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        comparison_service = ComparisonService(self.request)
        limit = self.request.GET.get("limit", 4)
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 4

        products = comparison_service.get_products(limit)

        if len(products) < 2:
            context["not_enough_products"] = True
            context["products"] = products
            return context

        attribute_names = set()
        product_attributes = {}
        product_average_prices = {}

        for product in products:
            attributes = ProductAttributeValue.objects.filter(
                product=product
            ).select_related("attribute")
            attr_dict = {}
            for attr_value in attributes:
                attr_name = attr_value.attribute.name
                attr_value_str = attr_value.value
                attribute_names.add(attr_name)
                attr_dict[attr_name] = attr_value_str
            product_attributes[product.id] = attr_dict

            product_prices = ProductPrice.objects.filter(product=product)
            prices = [pp.price for pp in product_prices]
            average_price = self.get_average_price(prices)
            product_average_prices[product.id] = average_price
        product_prices_map = {
            product.id: list(ProductPrice.objects.filter(product=product))
            for product in products
        }
        all_attribute_names = attribute_names
        differing_attributes = []
        for attr_name in all_attribute_names:
            values = set()
            for attr_dict in product_attributes.values():
                value = attr_dict.get(attr_name, "N/A")
                values.add(value)
            if len(values) > 1:
                differing_attributes.append(attr_name)

        no_differing_attributes = len(differing_attributes) == 0
        context["no_differing_attributes"] = no_differing_attributes

        show_diff = self.request.GET.get("show_diff")
        if show_diff == "on":
            show_diff = False
        else:
            show_diff = True
        context["show_diff"] = show_diff

        if show_diff:
            attributes_to_display = sorted(all_attribute_names)
        else:
            attributes_to_display = sorted(differing_attributes)

        filtered_product_attributes = {}
        for product_id, attr_dict in product_attributes.items():
            filtered_attr_dict = {}
            for attr_name in attributes_to_display:
                value = attr_dict.get(attr_name)
                if value is not None:
                    filtered_attr_dict[attr_name] = value
            filtered_product_attributes[product_id] = filtered_attr_dict

        data = {
            "products": products,
            "filtered_product_attributes": filtered_product_attributes,
            "product_average_prices": product_average_prices,
            "attribute_names": sorted(attribute_names),
            "differing_attributes": differing_attributes,
            "no_differing_attributes": no_differing_attributes,
            "product_prices_map": product_prices_map,
        }
        context.update(data)
        return context

    def get_average_price(self, prices):
        return sum(prices) / len(prices) if prices else 0


class RemoveViewedProductView(View):
    def post(self, request, product_id):
        service = ViewedProductService(user=request.user)
        service.remove_product(product_id)
        return redirect("product:viewed_products")


class ViewedProductListView(LoginRequiredMixin, ListView):
    model = ViewedProduct
    template_name = "product/components/viewed_products.html"
    context_object_name = "products"
    paginate_by = 20

    def get_context_data(self, **kwargs):
        viewed_product_service = ViewedProductService(self.request.user)
        limit = self.request.GET.get("limit", 20)
        try:
            limit = int(limit)
        except (ValueError, TypeError):
            limit = 20
        products = viewed_product_service.get_viewed_products(limit)
        context = super().get_context_data(**kwargs)
        context["products"] = products
        context["not_enough_products"] = len(products) == 0
        return context


class DiscountListView(ListView):
    """
    Представление списка активных скидок.

    Обновляет статус активности скидок (ProductDiscount, BundleDiscount, CartDiscount)
    в зависимости от текущего времени: активирует скидки, у которых сейчас период действия,
    и деактивирует те, у которых период действия прошёл или ещё не наступил.

    Формирует список скидок с типом, экземпляром и URL изображения (если есть),
    сортирует их по дате начала в порядке убывания.

    Attributes:
        template_name (str): Шаблон для отображения списка скидок.
        context_object_name (str): Имя переменной контекста для списка скидок.
    """

    template_name = "discounts/discount_list.html"
    context_object_name = "discounts"

    def get_queryset(self):
        """
        Возвращает отсортированный список активных скидок с дополнительными данными.
        """
        now_time = timezone.now()
        self._update_discount_statuses(now_time)
        return self._get_discount_list()

    def _update_discount_statuses(self, now_time):
        """
        Обновляет активный статус скидок в зависимости от текущего времени.
        """
        for model in (ProductDiscount, BundleDiscount, CartDiscount):
            model.objects.filter(
                Q(end_date__lt=now_time) | Q(start_date__gt=now_time), is_active=True
            ).update(is_active=False)

            model.objects.filter(
                Q(start_date__lte=now_time)
                & (Q(end_date__gte=now_time) | Q(end_date__isnull=True))
                & Q(is_active=False)
            ).update(is_active=True)

    def _get_discount_image_url(self, discount, discount_type):
        """
        Извлекает URL-адрес изображения для данной скидки.
        """
        image_url = None
        if discount_type == "product":
            image_url = self._get_product_image_url(discount)
        elif discount_type == "bundle":
            image_url = self._get_bundle_image_url(discount)
        return image_url

    def _get_product_image_url(self, discount):
        """
        Извлекает URL-адрес изображения для получения скидки на товар.
        """
        for product in discount.products.all():
            if product.image:
                return product.image.url
        for category in discount.categories.all():
            if category.image:
                return category.image.url
        return None

    def _get_bundle_image_url(self, discount):
        """
        Извлекает URL-адрес изображения для получения скидки на набор.
        """
        products = list(discount.group1_products.all()) + list(
            discount.group2_products.all()
        )
        for product in products:
            if product.image:
                return product.image.url

        categories = list(discount.group1_categories.all()) + list(
            discount.group2_categories.all()
        )
        for category in categories:
            if category.image:
                return category.image.url

        return None

    def _get_discount_list(self):
        """
        Извлекает и форматирует активные скидки.
        """
        product_discounts = ProductDiscount.objects.filter(is_active=True)
        bundle_discounts = BundleDiscount.objects.filter(is_active=True)
        cart_discounts = CartDiscount.objects.filter(is_active=True)

        discounts = []

        for dis in product_discounts:
            discounts.append(
                {
                    "type": "product",
                    "instance": dis,
                    "image_url": self._get_discount_image_url(dis, "product"),
                }
            )
        for dis in bundle_discounts:
            discounts.append(
                {
                    "type": "bundle",
                    "instance": dis,
                    "image_url": self._get_discount_image_url(dis, "bundle"),
                }
            )
        for dis in cart_discounts:
            discounts.append({"type": "cart", "instance": dis, "image_url": None})

        discounts.sort(key=lambda x: x["instance"].start_date, reverse=True)
        return discounts

    def get_context_data(self, **kwargs):
        """
        Добавляет текущую дату и время в контекст шаблона.
        """
        context = super().get_context_data(**kwargs)
        context["now"] = timezone.now()
        return context


class DiscountDetailView(DetailView):
    """
    Детальное представление конкретной скидки.

    Attributes:
        template_name (str): Шаблон для отображения деталей скидки.
        context_object_name (str): Имя переменной контекста для скидки.
    """

    template_name = "discounts/discount_details.html"
    context_object_name = "discount"

    def get_object(self):
        """
        Получает объект скидки на основе параметров URL.

        Исключения:
            Http404: если тип скидки не найден или объект не существует.
        """
        discount_type = self.kwargs.get("discount_type")
        pk = self.kwargs.get("pk")

        model_map = {
            "product": ProductDiscount,
            "bundle": BundleDiscount,
            "cart": CartDiscount,
        }
        model = model_map.get(discount_type)
        if not model:
            raise Http404("Тип скидки не найден")

        discount = get_object_or_404(model, pk=pk)
        return discount

    def get_context_data(self, **kwargs):
        """
        Добавляет в контекст тип скидки и URL изображения, если он есть.
        """
        context = super().get_context_data(**kwargs)
        discount = self.get_object()
        discount_type = self.kwargs.get("discount_type")
        image_url = None

        if discount_type == "product":

            for product in discount.products.all():
                if product.image:
                    image_url = product.image.url
                    break

            if not image_url:
                for category in discount.categories.all():
                    if category.image:
                        image_url = category.image.url
                        break

        elif discount_type == "bundle":

            for product in list(discount.group1_products.all()) + list(
                discount.group2_products.all()
            ):
                if product.image:
                    image_url = product.image.url
                    break

            if not image_url:
                for category in list(discount.group1_categories.all()) + list(
                    discount.group2_categories.all()
                ):
                    if category.image:
                        image_url = category.image.url
                        break

        context["discount_type"] = discount_type
        context["image_url"] = image_url

        return context
