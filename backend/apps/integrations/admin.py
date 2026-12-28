"""Django admin registration for integration discovery models."""

from django.contrib import admin

from apps.integrations.models import OCRScanDraft, POSSyncRecord


@admin.register(OCRScanDraft)
class OCRScanDraftAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "status",
        "extracted_barcode",
        "extracted_lot_number",
        "extracted_expiration_date",
        "is_prototype",
        "created_at",
    )
    list_filter = ("status", "is_prototype", "store")
    search_fields = ("extracted_barcode", "extracted_lot_number", "image_name")


@admin.register(POSSyncRecord)
class POSSyncRecordAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "store",
        "provider",
        "external_transaction_id",
        "status",
        "is_sandbox",
        "occurred_at",
    )
    list_filter = ("provider", "status", "is_sandbox", "store")
    search_fields = ("external_transaction_id",)
