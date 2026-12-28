"""Category and Product models for RafTakip catalog."""

from django.db import models


class Category(models.Model):
    """Product category scoped to a store."""

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="categories",
    )
    name = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["store", "name"],
                name="uq_category_store_name",
            ),
        ]

    def __str__(self) -> str:
        return self.name


class Product(models.Model):
    """Retail product identified by barcode within a store."""

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="products",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    barcode = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=200)
    sku = models.CharField(max_length=64, blank=True, default="")
    unit = models.CharField(max_length=32, default="adet")
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["store", "barcode"],
                name="uq_product_store_barcode",
            ),
        ]
        indexes = [
            models.Index(fields=["store", "is_active"], name="idx_product_store_active"),
            models.Index(fields=["store", "category"], name="idx_product_store_category"),
        ]

    def __str__(self) -> str:
        return f"{self.barcode} - {self.name}"
