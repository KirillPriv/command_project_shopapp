import json
from decimal import Decimal

from account.models import User
from cart.cart import Cart
from core.models import SiteSetting
from django.contrib import messages
from django.contrib.auth import login
from django.core.exceptions import ValidationError
from django.shortcuts import redirect
from django.views.generic import DetailView, ListView
from formtools.wizard.views import SessionWizardView

from .forms import ConfirmForm, DeliveryForm, PaymentForm, UserInfoForm
from .models import Order, OrderItem


def debug_data(data, label="DEBUG"):
    try:
        json.dumps(data)  # Проверка сериализуемости
        print(f"[{label}] ✅ Сериализуемо")
    except TypeError as e:
        print(f"[{label}] ❌ НЕ сериализуемо: {e}")
        print("Проблемные данные:", data)


class OrderWizard(SessionWizardView):
    """
    Управление шагами оформления заказа
    """

    template_name = "order/checkout_step.html"
    form_list = [
        ("user", UserInfoForm),
        ("delivery", DeliveryForm),
        ("payment", PaymentForm),
        ("confirm", ConfirmForm),
    ]

    def get_form_kwargs(self, step=None):
        kwargs = super().get_form_kwargs(step)
        if step == "user":
            kwargs["user"] = self.request.user
        return kwargs

    def _calculate_delivery(self, cart, delivery_type):
        """Вынесенный метод расчета стоимости доставки"""

        # Получаем настройки из базы (значения по умолчанию из ТЗ)
        STANDARD_COST = Decimal(SiteSetting.get("delivery_standard_cost", 200))
        EXPRESS_EXTRA_COST = Decimal(
            SiteSetting.get("delivery_express_extra_cost", 500)
        )
        FREE_THRESHOLD = Decimal(SiteSetting.get("delivery_free_threshold", 2000))

        # Рассчитываем базовую стоимость доставки (как для обычной)
        subtotal = cart.get_total_discounted_price()
        unique_sellers = len({item["seller_id"] for item in cart.cart.values()})

        if subtotal >= FREE_THRESHOLD and unique_sellers == 1:
            base_delivery = Decimal(0)
        else:
            base_delivery = STANDARD_COST

        # Добавляем надбавку для экспресс-доставки
        if delivery_type == "Экспресс":
            return float(base_delivery + EXPRESS_EXTRA_COST)
        return float(base_delivery)

    def get_context_data(self, form, **kwargs):
        context = super().get_context_data(form=form, **kwargs)

        if self.steps.current == "confirm":
            cart = Cart(self.request)
            delivery_data = self.get_cleaned_data_for_step("delivery") or {}

            delivery_type = delivery_data.get("delivery_type")
            delivery_cost = self._calculate_delivery(cart, delivery_type)

            cart_items = []
            for item in cart:
                cart_items.append(
                    {
                        "product_name": str(item["product"].name),
                        "quantity": int(item["quantity"]),
                        "price": float(item["price"]),
                        "total_price": float(item["total_price"]),
                    }
                )

            context.update(
                {
                    "cart_items": cart_items,
                    "delivery_type": str(delivery_type),
                    "delivery_address": f"{delivery_data.get('city')}, {delivery_data.get('address')}",
                    "total_price": float(cart.get_total_discounted_price())
                    + delivery_cost,
                }
            )
        return context

    def render_next_step(self, form, **kwargs):
        print("🟡 render_next_step вызван, шаг:", self.steps.current)
        return super().render_next_step(form, **kwargs)

    def render_done(self, form, **kwargs):
        print("🔴 render_done вызван")
        return super().render_done(form, **kwargs)

    def done(self, form_list, form_dict=None, **kwargs):
        """
        Завершающая обработка после прохождения всех шагов оформления заказа.

        Создает заказ в базе данных, очищает корзину покупок, сохраняет стоимость доставки
        в сессии и перенаправляет на соответствующую страницу оплаты.
        """
        print("✅ DONE вызван! Кол-во форм:", len(form_list))
        request = self.request
        cart = Cart(self.request)

        user_form = form_dict["user"]
        delivery_form = form_dict["delivery"]
        payment_form = form_dict["payment"]
        confirm_form = form_dict["confirm"]

        if not confirm_form.cleaned_data.get("confirm"):
            raise ValidationError("Подтвердите заказ перед оформлением.")

        # Регистрируем пользователя, если неавторизован
        if not request.user.is_authenticated:
            user = User.objects.create_user(
                username=user_form.cleaned_data["email"],
                email=user_form.cleaned_data["email"],
                password=user_form.cleaned_data["password"],
            )
            login(request, user, backend="account.authentication.EmailAuthBackend")
        else:
            user = request.user

        # доставка
        delivery_type = delivery_form.cleaned_data["delivery_type"]
        delivery_cost = self._calculate_delivery(cart, delivery_type)
        total_price = cart.get_total_discounted_price() + Decimal(delivery_cost)

        #  проверка корзины
        if len(cart) == 0:
            messages.error(
                request, "Ваша корзина пуста. Добавьте товары перед оформлением заказа."
            )
            return redirect("cart:cart_detail")

        #  Создаём заказ с учетом доставки
        order = Order.objects.create(
            user=user,
            delivery_type=delivery_type,
            delivery=delivery_form.to_delivery_json(),
            total_price=total_price,
            status="Оформлен",
        )

        # Создаём товары заказа
        for item in cart:
            OrderItem.objects.create(
                order=order,
                product_price=item["product_price"],
                quantity=item["quantity"],
                item_price=item["total_price"],
            )

        cart.clear()  # Очистить корзину после оформления
        # request.session["delivery_cost"] = float(delivery_cost)

        # Определяем тип оплаты и перенаправляем в приложение payment
        if payment_form.cleaned_data["payment_type"] == "card":
            return redirect("payment:payment", order_id=order.id)
        else:
            return redirect("payment:payment_someone", order_id=order.id)


class OrderHistoryView(ListView):
    model = Order
    template_name = "order/history.html"
    context_object_name = "orders"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user).order_by("-created_at")


class OrderDetailView(DetailView):
    model = Order
    template_name = "order/oneorder.html"
    context_object_name = "order"

    def get_queryset(self):
        return Order.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order = self.get_object()

        # Показываем кнопку оплаты, если заказ не оплачен
        context["show_payment_button"] = order.status not in ["Оплачено", "Отменён"]
        return context
