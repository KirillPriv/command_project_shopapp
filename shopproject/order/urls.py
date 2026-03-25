from django.urls import path

from . import forms
from .views import OrderDetailView, OrderHistoryView, OrderWizard

app_name = "order"

order_forms = [forms.UserInfoForm, forms.DeliveryForm, forms.PaymentForm]

urlpatterns = [
    path(
        "checkout/",
        OrderWizard.as_view(
            OrderWizard.form_list, template_name="order/checkout_step.html"
        ),
        name="checkout",
    ),
    path("order_history/<pk>/", OrderHistoryView.as_view(), name="order_history"),
    path("order/<int:pk>/", OrderDetailView.as_view(), name="order_detail"),
]
