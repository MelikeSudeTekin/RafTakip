"""URL routing for RafTakip product catalog."""

from django.urls import path

from apps.catalog.views import (
    CategoryDetailView,
    CategoryListCreateView,
    ProductBarcodeLookupView,
    ProductDetailView,
    ProductListCreateView,
)

urlpatterns = [
    path("categories/", CategoryListCreateView.as_view(), name="catalog-category-list-create"),
    path("categories/<int:pk>/", CategoryDetailView.as_view(), name="catalog-category-detail"),
    path("products/", ProductListCreateView.as_view(), name="catalog-product-list-create"),
    path("products/lookup/", ProductBarcodeLookupView.as_view(), name="catalog-product-lookup"),
    path("products/<int:pk>/", ProductDetailView.as_view(), name="catalog-product-detail"),
]
