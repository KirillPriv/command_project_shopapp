from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1  # добавляет одно пустое поле в админке
    autocomplete_fields = [
        "product_price"
    ]  # автопоиск по полю, вместо выпадающего списка


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    Административная панель для модели Order

    Attributes:
            list_display (tuple): Поля, отображаемые в списке заказа.
            ordering (tuple): Поля для сортировки.
            search_fields (tuple): Поля для поиска.
    """

    list_display = (
        "pk",
        "user_verbose",
        "created_at",
        "status",
        "total_price",
        "is_active",
        "discount",
        "delivery_type",
        "delivery",
    )
    ordering = ("pk",)
    search_fields = "delivery_type", "status"

    inlines = [OrderItemInline]

    def get_queryset(self, request):
        """
        Подгрузка пользователя к каждому заказу
        """
        return Order.objects.select_related("user")

    def user_verbose(self, obj: Order):
        """
        Отображение имени пользователя в заказе.
        Если имени нет - то отображается email.
        """
        return obj.user.username or obj.user.email


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    """
    Административная панель для модели OrderItem

    Attributes:
            list_display (tuple): Поля, отображаемые в одном товаре из заказа.
            ordering (tuple): Поля для сортировки.
            search_fields (tuple): Поля для поиска.
    """

    list_display = "pk", "order", "product_price", "quantity", "item_price"
    ordering = ("pk",)
    search_fields = "product_price", "item_price"

    def get_queryset(self, request):
        """
        Подгрузка заказа, и товара
        """
        return OrderItem.objects.select_related("order", "product_price")
