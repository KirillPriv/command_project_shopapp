import random

from django.core.cache import cache, caches
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import TemplateView
from order.models import Order
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import PaymentSerializer
from .services import PaymentService
from .tasks import process_payment_task

payment_cache = caches["payment_cache"]


class PaymentAPIView(APIView):
    """
    API для обработки платежей.

    Принимает POST-запросы с данными платежа (номер заказа, карты и сумму).
    Возвращает JSON с результатом обработки платежа.
    """

    def post(self, request):
        """
        Обрабатывает платежную транзакцию.

        Параметры запроса:
        - order_id: ID заказа
        - card_number: номер карты (до 8 цифр)
        - amount: сумма к оплате

        Возвращает:
        - 200 OK с статусом 'success' в случае успешной оплаты
        - 400 Bad Request с статусом 'error' и сообщением в случае ошибки
        """
        serializer = PaymentSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        order_id = serializer.validated_data["order_id"]
        card_number = serializer.validated_data["card_number"]
        amount = serializer.validated_data["amount"]

        success, message = PaymentService.process_payment(order_id, card_number, amount)

        if success:
            return Response(
                {"status": "success", "message": message}, status=status.HTTP_200_OK
            )
        else:
            return Response(
                {"status": "error", "message": message},
                status=status.HTTP_400_BAD_REQUEST,
            )


class PaymentView(TemplateView):
    """
    Страница оплаты картой.

    Отображает форму для ввода номера карты при выборе способа оплаты "Онлайн картой".
    """

    template_name = "payment/payment.html"

    def get_context_data(self, **kwargs):
        """
        Добавляет объект заказа в контекст шаблона.
        """
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get("order_id")
        context["order"] = get_object_or_404(Order, pk=order_id)
        return context


class PaymentSomeoneView(TemplateView):
    """
    Страница оплаты со случайного счета.

    Отображает форму для генерации случайного счета при выборе способа оплаты
    "Онлайн со случайного чужого счета".
    """

    template_name = "payment/paymentsomeone.html"

    def get_context_data(self, **kwargs):
        """
        Добавляет объект заказа в контекст шаблона.
        """
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get("order_id")
        context["order"] = get_object_or_404(Order, pk=order_id)
        return context


class PaymentProgressView(TemplateView):
    """
    Страница ожидания подтверждения платежа.

    Отображает анимацию загрузки и автоматически проверяет статус платежа.
    При завершении платежа перенаправляет пользователя на страницу заказа.
    """

    template_name = "payment/progressPayment.html"

    def get_context_data(self, **kwargs):
        """
        Добавляет объект заказа в контекст шаблона.
        """
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get("order_id")
        context["order"] = get_object_or_404(Order, pk=order_id)
        return context


def process_payment(request, order_id):
    """
    Обрабатывает данные платежа и запускает фоновую задачу оплаты.

    Для способа "random" генерирует случайный номер счета, если он не был предоставлен.
    Запускает Celery-задачу process_payment_task для обработки платежа в фоне.
    Перенаправляет на страницу отслеживания статуса платежа.
    """
    if request.method == "POST":
        order = get_object_or_404(Order, pk=order_id)
        payment_type = request.POST.get("payment_type")
        card_number = request.POST.get("card_number")

        # Для случайного счета генерируем номер
        if payment_type == "random" and not card_number:
            card_number = str(random.randint(10000000, 99999999))

        # Запускаем фоновую задачу
        process_payment_task.delay(
            order_id=order.id, card_number=card_number, amount=float(order.total_price)
        )

        return redirect("payment:payment_progress", order_id=order.id)

    return redirect("order:payment", order_id=order_id)


def payment_status(request, order_id):
    """
    Проверяет статус платежа для указанного заказа.

    Возвращает JSON-объект с текущим статусом платежа:
    - success: true/false (если платеж завершен)
    - message: сообщение о результате
    - status: 'processing' если платеж еще в обработке

    Использует кеш для хранения результатов платежа.
    """
    print(f"Payment cache type: {type(payment_cache)}")
    print(f"Cache keys: {payment_cache.keys('*')}")
    result = payment_cache.get(f"payment_result_{order_id}")
    print(f"Payment status for {order_id}: {result}")
    if result:
        return JsonResponse(result)
    else:
        return JsonResponse({"status": "processing", "message": "Платеж в обработке"})


class PaymentSuccessView(TemplateView):
    template_name = "payment/payment_success.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs["order_id"]
        context["order"] = get_object_or_404(Order, pk=order_id)
        return context


class PaymentFailedView(TemplateView):
    template_name = "payment/payment_failed.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get("order_id")
        context["order"] = get_object_or_404(Order, pk=order_id)
        context["error_message"] = self.request.GET.get(
            "message", "Неизвестная ошибка оплаты"
        )
        return context


class PaymentTimeoutView(TemplateView):
    template_name = "payment/payment_timeout.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        order_id = self.kwargs.get("order_id")
        context["order"] = get_object_or_404(Order, pk=order_id)
        return context
