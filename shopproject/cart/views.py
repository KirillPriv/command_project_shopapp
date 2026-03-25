from django.http import HttpRequest, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_GET, require_POST
from product.models import ProductPrice

from .cart import Cart
from .forms import CartAddProductForm


def cart_remove(request: HttpRequest, product_price_id: int) -> HttpResponse:
    """
    Удалить товар с заданным product_price_id из корзины.

    Args:
        request (HttpRequest): HTTP-запрос.
        product_price_id (int): ID объекта ProductPrice для удаления из корзины.

    Returns:
        HttpResponse: Перенаправление на страницу с деталями корзины.
    """
    cart = Cart(request)
    product_price = get_object_or_404(ProductPrice, id=product_price_id)
    cart.remove(product_price)
    return redirect("cart:cart_detail")


def cart_detail(request: HttpRequest) -> HttpResponse:
    """
    Отобразить содержимое корзины.

    Args:
        request (HttpRequest): HTTP-запрос.

    Returns:
        HttpResponse: Рендер шаблона с корзиной.
    """
    cart = Cart(request)
    return render(request, "cart/cart.html", {"cart": cart})


@require_POST
def cart_add(request: HttpRequest, product_price_id: int) -> HttpResponse:
    """
    Обрабатывает добавление товара в корзину через POST-запрос. Поддерживает как обычные запросы,
    так и AJAX-запросы (возвращает JSON).

    При получении запроса проверяет наличие товара с заданным ID, валидирует форму с количеством
    и флагом обновления количества. Добавляет товар в корзину, учитывая остаток на складе.

    Args:
        request (HttpRequest): Объект HTTP-запроса с параметрами:
            - POST:
                - quantity (int): количество товара для добавления или обновления
                - update (bool): если True, количество заменяется на указанное, иначе увеличивается
            - Headers:
                - x-requested-with: 'XMLHttpRequest' для AJAX-запросов
        product_price_id (int): ID объекта ProductPrice, который нужно добавить в корзину

    Returns:
        HttpResponse:
            - Для AJAX-запросов возвращает JSON с результатом операции:
                - success (bool): статус успеха
                - cart_item_count (int): общее количество товаров в корзине
                - cart_total (Decimal): общая стоимость корзины
                - error (str, при ошибке): сообщение об ошибке
            - Для обычных запросов:
                - При успехе — редирект на страницу корзины
                - При ошибке валидации — редирект на страницу товара

    Raises:
        Http404: Если объект ProductPrice с указанным ID не найден
    """
    cart = Cart(request)
    product_price = get_object_or_404(ProductPrice, id=product_price_id)
    form = CartAddProductForm(request.POST, max_quantity=product_price.stock)

    if form.is_valid():
        cd = form.cleaned_data
        quantity = cd["quantity"]
        update_quantity = cd["update"]

        product_price_id_str = str(product_price.id)
        before_quantity = cart.cart.get(product_price_id_str, {}).get("quantity", 0)
        after_quantity = cart.add(
            product_price=product_price,
            quantity=quantity,
            update_quantity=update_quantity,
        )

        added = (
            after_quantity - before_quantity if not update_quantity else after_quantity
        )

        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            if not update_quantity and added < quantity:
                return JsonResponse(
                    {
                        "success": False,
                        "error": (
                            f"Можно добавить не более {product_price.stock} шт. "
                            f"В корзине сейчас {after_quantity}. "
                            f"Было добавлено ещё {added} шт."
                        ),
                    },
                    status=400,
                )

            if update_quantity and after_quantity != quantity:
                return JsonResponse(
                    {
                        "success": False,
                        "error": (
                            f"Можно добавить не более {product_price.stock} шт. "
                            f"В корзине сейчас {after_quantity}."
                        ),
                    },
                    status=400,
                )

            return JsonResponse(
                {
                    "success": True,
                    "cart_item_count": len(cart),
                    "cart_total": cart.get_total_price(),
                }
            )

        else:
            return redirect("cart:cart_detail")

    else:
        if request.headers.get("x-requested-with") == "XMLHttpRequest":
            return JsonResponse(
                {"success": False, "error": "Некорректные данные"}, status=400
            )

        return redirect(
            reverse("product:product_detail_view", args=[product_price.product.id])
        )


@require_GET
def cart_increment(request: HttpRequest, product_price_id: int) -> HttpResponse:
    """
    Увеличить количество товара в корзине на 1, если не превышен stock.

    Args:
        request (HttpRequest): HTTP-запрос.
        product_price_id (int): ID объекта ProductPrice для увеличения количества.

    Returns:
        HttpResponse: Перенаправление на страницу с деталями корзины.
    """
    cart = Cart(request)
    product_price = get_object_or_404(ProductPrice, id=product_price_id)

    if product_price.stock > 0:
        cart.add(product_price=product_price, quantity=1, update_quantity=False)

    return redirect("cart:cart_detail")


@require_GET
def cart_decrement(request: HttpRequest, product_price_id: int) -> HttpResponse:
    """
    Уменьшить количество товара в корзине на 1. Если количество станет меньше 1, удалить товар из корзины.

    Args:
        request (HttpRequest): HTTP-запрос.
        product_price_id (int): ID объекта ProductPrice для уменьшения количества.

    Returns:
        HttpResponse: Перенаправление на страницу с деталями корзины.
    """
    cart = Cart(request)
    product_price = get_object_or_404(ProductPrice, id=product_price_id)
    product_price_id_str = str(product_price.id)

    if product_price_id_str in cart.cart:
        current_quantity = cart.cart[product_price_id_str]["quantity"]
        new_quantity = current_quantity - 1
        if new_quantity < 1:
            cart.remove(product_price)
        else:
            cart.add(
                product_price=product_price, quantity=new_quantity, update_quantity=True
            )
    return redirect("cart:cart_detail")
