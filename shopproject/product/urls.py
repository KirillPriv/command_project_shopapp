from django.urls import path

from .views import (
    ComparisonView,
    DiscountDetailView,
    DiscountListView,
    ProductDetailsView,
    ProductPriceCreateView,
    ProductPriceDeleteView,
    ProductPriceUpdateView,
    ProductReviewAjaxLoadView,
    ProductReviewView,
    RemoveViewedProductView,
    SellerDetailView,
    ViewedProductListView,
    add_to_comparison,
    remove_from_comparison,
)

app_name = "product"

urlpatterns = [
    path(
        "reviews/<int:product_id>/", ProductReviewView.as_view(), name="product_reviews"
    ),
    path(
        "reviews/<int:product_id>/load/",
        ProductReviewAjaxLoadView.as_view(),
        name="product_reviews_load",
    ),
    path("<int:pk>/", ProductDetailsView.as_view(), name="product_detail_view"),
    path("seller/add-price/", ProductPriceCreateView.as_view(), name="add_price"),
    path(
        "seller/edit-price/<int:pk>/",
        ProductPriceUpdateView.as_view(),
        name="edit_price",
    ),
    path(
        "seller/delete-price/<int:pk>/",
        ProductPriceDeleteView.as_view(),
        name="delete_price",
    ),
    path("comparison/", ComparisonView.as_view(), name="comparison_view"),
    path(
        "comparison/add/<int:product_id>/", add_to_comparison, name="add_to_comparison"
    ),
    path(
        "comparison/remove/<int:product_id>/",
        remove_from_comparison,
        name="remove_from_comparison",
    ),
    path(
        "remove/<int:product_id>/",
        RemoveViewedProductView.as_view(),
        name="remove_viewed_product",
    ),
    path("viewed/", ViewedProductListView.as_view(), name="viewed_products"),
    path("discounts/", DiscountListView.as_view(), name="discount_list"),
    path(
        "discounts/<str:discount_type>/<int:pk>/",
        DiscountDetailView.as_view(),
        name="discount_detail",
    ),
]
