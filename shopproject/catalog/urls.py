from django.urls import path

from .views import (
    CategoryCreateView,
    CategoryDeleteView,
    CategoryDetailsView,
    CategoryListView,
    CategoryUpdateView,
    ProductCatalogView,
)

app_name = "catalog"

urlpatterns = [
    path("categories/", CategoryListView.as_view(), name="category_list"),
    path("category/<int:pk>/", CategoryDetailsView.as_view(), name="category_details"),
    path("category/new/", CategoryCreateView.as_view(), name="category_create"),
    path(
        "category/<int:pk>/edit/", CategoryUpdateView.as_view(), name="category_update"
    ),
    path(
        "category/<int:pk>/delete/",
        CategoryDeleteView.as_view(),
        name="category_delete",
    ),
    path("catalog_list/", ProductCatalogView.as_view(), name="catalog_list"),
]
