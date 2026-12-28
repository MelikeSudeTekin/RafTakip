"""Django admin registrations for inventory models."""

from django.contrib import admin

from apps.inventory.models import ExpiryAlert, LotBatch, StockMovement


@admin.register(LotBatch)
class LotBatchAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "product",
        "lot_number",
        "expiration_date",
        "initial_quantity",
        "remaining_quantity",
        "status",
    )
    list_filter = ("status", "store", "expiration_date")
    search_fields = ("lot_number", "product__barcode", "product__name")
    readonly_fields = ("created_at", "updated_at")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "lot_batch",
        "movement_type",
        "quantity",
        "performed_by",
        "created_at",
    )
    list_filter = ("movement_type", "store", "created_at")
    search_fields = ("lot_batch__lot_number", "lot_batch__product__barcode", "reason")
    readonly_fields = ("created_at",)


@admin.register(ExpiryAlert)
class ExpiryAlertAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "lot_batch",
        "alert_level",
        "alert_date",
        "days_remaining",
        "is_acknowledged",
        "created_at",
    )
    list_filter = ("alert_level", "is_acknowledged", "alert_date", "store")
    search_fields = ("lot_batch__lot_number", "lot_batch__product__barcode", "idempotency_key")
    readonly_fields = ("idempotency_key", "created_at", "acknowledged_at")
