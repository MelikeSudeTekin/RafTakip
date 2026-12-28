"""Models for OCR human-verification drafts and POS sandbox sync records."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class OCRScanDraft(models.Model):
    """Stores OCR prototype extraction candidates awaiting human verification.

    An OCR draft NEVER creates inventory/lot records automatically. A staff
    member must explicitly confirm verified values via the confirmation service.
    """

    class Status(models.TextChoices):
        PENDING_VERIFICATION = "PENDING_VERIFICATION", "Doğrulama Bekliyor"
        CONFIRMED = "CONFIRMED", "Onaylandı"
        REJECTED = "REJECTED", "Reddedildi"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="ocr_drafts",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_ocr_drafts",
    )
    verified_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="verified_ocr_drafts",
        null=True,
        blank=True,
    )
    adapter_name = models.CharField(max_length=64, default="heuristic_prototype_v1")
    is_prototype = models.BooleanField(default=True)
    image_name = models.CharField(max_length=255, blank=True, default="")
    raw_text = models.TextField(blank=True, default="")
    extracted_barcode = models.CharField(max_length=64, blank=True, default="")
    extracted_lot_number = models.CharField(max_length=64, blank=True, default="")
    extracted_expiration_date = models.DateField(null=True, blank=True)
    confidence_score = models.FloatField(default=0.0)
    warnings = models.JSONField(default=list, blank=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.PENDING_VERIFICATION,
    )
    verified_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.CharField(max_length=255, blank=True, default="")
    confirmed_lot_batch = models.ForeignKey(
        "inventory.LotBatch",
        on_delete=models.PROTECT,
        related_name="ocr_source_drafts",
        null=True,
        blank=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at", "-id")
        indexes = [
            models.Index(fields=["store", "status", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"OCRDraft#{self.pk} ({self.status})"


class POSSyncRecord(models.Model):
    """Idempotent log of POS sale events processed against FEFO inventory."""

    class Status(models.TextChoices):
        SANDBOX_PROCESSED = "SANDBOX_PROCESSED", "Sandbox İşlendi"
        FAILED = "FAILED", "Başarısız"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="pos_sync_records",
    )
    triggered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="triggered_pos_syncs",
        null=True,
        blank=True,
    )
    provider = models.CharField(max_length=64, default="sandbox_pos_v1")
    external_transaction_id = models.CharField(max_length=128)
    is_sandbox = models.BooleanField(default=True)
    status = models.CharField(
        max_length=24,
        choices=Status.choices,
        default=Status.SANDBOX_PROCESSED,
    )
    occurred_at = models.DateTimeField()
    payload_summary = models.JSONField(default=dict, blank=True)
    reconciliation_summary = models.JSONField(default=dict, blank=True)
    error_message = models.CharField(max_length=255, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at", "-id")
        constraints = [
            models.UniqueConstraint(
                fields=["store", "provider", "external_transaction_id"],
                name="uq_pos_sync_store_provider_tx",
            ),
        ]
        indexes = [
            models.Index(fields=["store", "status", "created_at"]),
        ]

    def __str__(self) -> str:
        return f"POS[{self.provider}:{self.external_transaction_id}] ({self.status})"
