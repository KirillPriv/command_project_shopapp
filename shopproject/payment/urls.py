from django.urls import path

from .views import (
    PaymentAPIView,
    PaymentFailedView,
    PaymentProgressView,
    PaymentSomeoneView,
    PaymentSuccessView,
    PaymentTimeoutView,
    PaymentView,
    payment_status,
    process_payment,
)

app_name = "payment"

urlpatterns = [
    path("api/process/", PaymentAPIView.as_view(), name="api_payment"),
    path("<int:order_id>/", PaymentView.as_view(), name="payment"),
    path(
        "someone/<int:order_id>/", PaymentSomeoneView.as_view(), name="payment_someone"
    ),
    path(
        "progress/<int:order_id>/",
        PaymentProgressView.as_view(),
        name="payment_progress",
    ),
    path("process/<int:order_id>/", process_payment, name="process_payment"),
    path("status/<int:order_id>/", payment_status, name="payment_status"),
    path(
        "success/<int:order_id>/", PaymentSuccessView.as_view(), name="payment_success"
    ),
    path("failed/<int:order_id>/", PaymentFailedView.as_view(), name="payment_failed"),
    path(
        "timeout/<int:order_id>/", PaymentTimeoutView.as_view(), name="payment_timeout"
    ),
]
