from django.core.management.base import BaseCommand
from order.models import Order
from payment.tasks import process_payment_task


class Command(BaseCommand):
    help = "Process payment for order"

    def add_arguments(self, parser):
        parser.add_argument("order_id", type=int, help="Order ID to process payment")

    def handle(self, *args, **options):
        order_id = options["order_id"]

        try:
            order = Order.objects.get(pk=order_id)
            # Здесь можно добавить логику для получения номера карты и суммы
            # Для примера используем фиктивные данные
            card_number = "12345678"  # В реальности нужно получить из заказа
            amount = order.total_amount

            success, message = process_payment_task(order_id, card_number, amount)

            if success:
                self.stdout.write(
                    self.style.SUCCESS(f"Payment processed successfully: {message}")
                )
            else:
                self.stdout.write(self.style.ERROR(f"Payment failed: {message}"))

        except Order.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f"Order with ID {order_id} does not exist")
            )
