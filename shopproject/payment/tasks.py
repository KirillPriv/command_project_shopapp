import logging

from celery import shared_task
from django.core.cache import cache, caches
from order.models import Order

from .services import PaymentService

logger = logging.getLogger(__name__)

payment_cache = caches["payment_cache"]


@shared_task
def process_payment_task(order_id, card_number, amount):
    """
    Фоновая задача для обработки платежа
    """
    logger.info(f"Начало обработки платежа для заказа {order_id}")
    success, message = PaymentService.process_payment(order_id, card_number, amount)
    logger.info(f"Результат платежа: success={success}, message={message}")
    try:
        order = Order.objects.get(pk=order_id)
        # Обновляем статус заказа
        if success:
            order.status = "Оплачено"
        else:
            order.status = "Не оплачено"
        order.save()
        logger.info(f"Статус заказа {order_id} обновлен в базе данных")
        # Сохраняем результат в кеше

        # cache.set(f'payment_result_{order_id}', {
        #     'success': 'true' if success else 'false',
        #     'message': message,
        #     'status': 'done' if success else 'error'
        # }, timeout=60 * 5)
        cache_key = f"payment_result_{order_id}"
        cache_data = {
            "success": "true" if success else "false",
            "message": message,
            "status": "done" if success else "error",
        }
        payment_cache.set(cache_key, cache_data, timeout=60 * 5)
        logger.info(f"Данные платежа сохранены в кэше: {cache_key} => {cache_data}")
        return success, message
    except Order.DoesNotExist:
        return False, "Заказ не найден"
