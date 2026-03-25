import copy

from core.models import SiteSetting
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth import logout as django_logout
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.views import (
    LogoutView,
    PasswordResetCompleteView,
    PasswordResetConfirmView,
    PasswordResetDoneView,
    PasswordResetView,
)
from django.core.cache import cache
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.http import HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import CreateView, DetailView, TemplateView, UpdateView
from product.models import ProductPrice

from .forms import ProfileUpdateForm, UserRegistrationForm
from .mixins import AnonymousRequiredMixin
from .models import Profile


class ShowPersonalAccountPage(DetailView):
    """Класс для просмотра личного кабинета"""

    template_name = "account/account_detail.html"
    model = Profile
    context_object_name = "profile"


class ShowProfilePageView(UpdateView):
    """Класс для просмотра и редактирования страницы профиля пользователя"""

    model = Profile
    template_name = "account/profile.html"
    context_object_name = "profile"
    form_class = ProfileUpdateForm

    def form_valid(self, form):
        """Если форма валидна - то передаём сообщение"""
        response = super().form_valid(form)
        messages.success(self.request, "Изменения сохранены")  # передаём сообщение
        return response

    def get_success_url(self):
        """После обновления данных, остаёмся на той же странице"""
        return reverse(
            "account:profile",
            kwargs={"pk": self.object.pk},
        )

    def get_form_kwargs(self):
        """Метод для передачи текущего пользователя в форму"""
        kwargs = super().get_form_kwargs()
        kwargs["user"] = self.request.user  # передаем user в форму
        return kwargs

    def get_object(self, queryset=None):
        """Получаем профиль по pk из URL."""
        return get_object_or_404(Profile, pk=self.kwargs["pk"])

    def dispatch(self, request, *args, **kwargs):
        """
        Метод для проверки залогинен пользователь или нет.
        Если нет - то перенаправляем на страницу входа
        """
        profile = self.get_object()
        if not request.user.is_authenticated:
            return redirect("account:login")
        if (
            profile.id != self.request.user.profile.id
        ):  # если пользователь пытается посмотреть чужой профиль
            raise PermissionDenied("Ошибка доступа к профилю!")
        return super().dispatch(request, *args, **kwargs)


class Logout(LogoutView):
    """Класс для разлогирования пользователя"""

    next_page = reverse_lazy("account:login")

    def dispatch(self, request, *args, **kwargs):
        """Метод для того чтобы пользователь мог разлогиниться по методу GET"""
        if request.method == "GET":
            if request.user.is_authenticated:
                user_cart_key = f"cart_auth_user_{request.user.id}"
                cart_data = request.session.get(user_cart_key, {}).copy()
            else:
                user_cart_key = None
                cart_data = {}

            django_logout(request)

            if cart_data and user_cart_key:
                request.session[user_cart_key] = cart_data
                request.session.modified = True

            if "cart_anonymous" in request.session:
                del request.session["cart_anonymous"]
                request.session.modified = True

            return redirect(self.next_page)
        return HttpResponseNotAllowed(["GET", "POST"])


class RegisterView(CreateView):
    """Класс для создания нового пользователя"""

    form_class = UserRegistrationForm  # Указываем класс формы на основе, которой будет создана новая сущность
    template_name = "account/register.html"
    success_url = reverse_lazy("core:index")

    def dispatch(self, request, *args, **kwargs):
        """
        Метод для проверки залогинен пользователь или нет.
        Если да - то перенаправляем на главную страницу
        """
        if request.user.is_authenticated:
            return redirect("core:index")
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        """Метод нужен для аутентификации пользователя"""
        response = super().form_valid(form)  # получаем валидные данные от пользователя
        password = form.cleaned_data.get("password")  # получаем пароль
        email = form.cleaned_data.get("email")  # получаем почту
        user = authenticate(
            self.request, username=email, password=password  # логинимся по почте
        )
        if user:
            # входим от новосозданного пользователя
            login(request=self.request, user=user)
        return response


class AnonymousPasswordResetView(AnonymousRequiredMixin, PasswordResetView):
    """Класс для анонимного пользователя. Если нет - то перенаправляем на главную страницу"""

    template_name = "account/password_reset_form.html"
    email_template_name = "account/password_reset_email.html"
    html_email_template_name = "account/password_reset_email.html"
    success_url = reverse_lazy("account:password_reset_done")


class AnonymousPasswordResetDoneView(AnonymousRequiredMixin, PasswordResetDoneView):
    """Класс для анонимного пользователя. Если нет - то перенаправляем на главную страницу"""

    template_name = "account/password_reset_done.html"


class AnonymousPasswordResetConfirmView(
    AnonymousRequiredMixin, PasswordResetConfirmView
):
    """Класс для анонимного пользователя. Если нет - то перенаправляем на главную страницу"""

    template_name = "account/password_reset_confirm.html"
    success_url = reverse_lazy("account:password_reset_complete")


class AnonymousPasswordResetCompleteView(
    AnonymousRequiredMixin, PasswordResetCompleteView
):
    """Класс для анонимного пользователя. Если нет - то перенаправляем на главную страницу"""

    template_name = "account/password_reset_complete.html"


class SellerDetailView(DetailView):
    """
    Детальная страница продавца
    """

    model = Profile
    template_name = "account/seller_detail.html"
    context_object_name = "seller_profile"
    pk_url_kwarg = "pk"

    def get_object(self, queryset=None):
        """Переопределяем для точного поиска продавца"""
        return get_object_or_404(
            Profile.objects.select_related("user"),
            user__id=self.kwargs["pk"],
            roles="seller",
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        seller = self.object

        profile_cache_key = f"seller_profile_{seller.id}"
        top_products_cache_key = f"seller_top_products_{seller.id}"

        cached_profile = cache.get(profile_cache_key)
        profile_cache_timeout = int(SiteSetting.get("CACHE_TIMEOUT_24H", 86400))
        if cached_profile:
            context["cached_profile"] = copy.deepcopy(cached_profile)
        else:
            cached_data = {
                "shop_name": seller.shop_name,
                "description": seller.shop_description,
                "avatar": (
                    seller.avatar.url if seller.avatar and seller.avatar.url else None
                ),
                "full_name": seller.full_name,
                "address": seller.address,
                "created_at": seller.created_at,
            }
            context["cached_profile"] = cached_data
            cache.set(profile_cache_key, cached_data, profile_cache_timeout)

        top_limit = 10
        top_products = cache.get(top_products_cache_key)
        top_products_cache_timeout = int(
            SiteSetting.get("SELLER_TOP_PRODUCTS_CACHE_TIMEOUT", 3600)
        )
        if top_products is None:
            top_products = (
                ProductPrice.objects.filter(
                    seller=seller.user, is_active=True, product__is_active=True
                )
                .select_related("product")
                .annotate(sales_count=Count("order_items"))
                .order_by("-sales_count")[:top_limit]
            )
            cache.set(
                top_products_cache_key, top_products, timeout=top_products_cache_timeout
            )

        context["top_products"] = top_products

        return context


class SellerDashboardView(LoginRequiredMixin, TemplateView):
    """Личный кабинет продавца"""

    template_name = "account/seller_dashboard.html"

    def dispatch(self, request, *args, **kwargs):
        """Проверяем, продавец ли к нам зашёл, если нет - перенаправляем"""

        if (
            not hasattr(request.user, "profile")
            or request.user.profile.roles != "seller"
        ):
            return redirect(reverse_lazy("core:index"))
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context["shop_name"] = user.profile.shop_name
        context["product_prices"] = ProductPrice.objects.filter(
            seller=user
        ).select_related("product")
        return context
