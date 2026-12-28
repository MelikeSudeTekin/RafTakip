"""Django admin registrations for catalog models."""

from django.contrib import admin

from apps.catalog.models import Category, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "store", "is_active", "updated_at")
    list_filter = ("is_active", "store")
    search_fields = ("name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("id", "barcode", "name", "category", "store", "unit", "is_active")
    list_filter = ("is_active", "store", "category")
    search_fields = ("barcode", "name", "sku")
