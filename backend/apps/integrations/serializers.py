"""Serializers for OCR prototype drafts and POS sandbox endpoints."""

from __future__ import annotations

from rest_framework import serializers

from apps.catalog.models import Product
from apps.integrations.models import OCRScanDraft, POSSyncRecord


class OCRScanDraftSerializer(serializers.ModelSerializer):
    """Read serializer for OCR scan drafts."""

    requires_human_verification = serializers.SerializerMethodField()

    class Meta:
        model = OCRScanDraft
        fields = [
            "id",
            "store",
            "created_by",
            "verified_by",
            "adapter_name",
            "is_prototype",
            "requires_human_verification",
            "image_name",
            "raw_text",
            "extracted_barcode",
            "extracted_lot_number",
            "extracted_expiration_date",
            "confidence_score",
            "warnings",
            "status",
            "verified_at",
            "rejection_reason",
            "confirmed_lot_batch",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_requires_human_verification(self, obj: OCRScanDraft) -> bool:
        return obj.status == OCRScanDraft.Status.PENDING_VERIFICATION


class OCRScanDraftCreateSerializer(serializers.Serializer):
    """Input serializer for creating an OCR prototype scan draft."""

    raw_text = serializers.CharField(max_length=2000, allow_blank=False, trim_whitespace=True)
    image_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    store_id = serializers.IntegerField(required=False, min_value=1)


class OCRScanDraftConfirmSerializer(serializers.Serializer):
    """Input serializer requiring explicit human-verified fields before lot intake."""

    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.all(),
        required=False,
        allow_null=True,
    )
    barcode = serializers.CharField(max_length=64, required=False, allow_blank=True)
    lot_number = serializers.CharField(max_length=64, allow_blank=False, trim_whitespace=True)
    expiration_date = serializers.DateField()
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if attrs.get("product") is None and not (attrs.get("barcode") or "").strip():
            raise serializers.ValidationError(
                {"product": "Onay için ürün veya barkod bilgisi zorunludur."}
            )
        return attrs


class OCRScanDraftRejectSerializer(serializers.Serializer):
    """Input serializer for rejecting an OCR draft."""

    rejection_reason = serializers.CharField(
        max_length=255, required=False, allow_blank=True, default=""
    )


class POSSaleLineSerializer(serializers.Serializer):
    """Single POS sale line item."""

    barcode = serializers.CharField(max_length=64, allow_blank=False, trim_whitespace=True)
    quantity = serializers.IntegerField(min_value=1)


class POSSandboxSaleSerializer(serializers.Serializer):
    """Input serializer for sandbox POS sale contract reconciliation."""

    external_transaction_id = serializers.CharField(
        max_length=128, allow_blank=False, trim_whitespace=True
    )
    occurred_at = serializers.DateTimeField()
    lines = POSSaleLineSerializer(many=True, min_length=1)
    store_id = serializers.IntegerField(required=False, min_value=1)


class POSSyncRecordSerializer(serializers.ModelSerializer):
    """Read serializer for POS sync records."""

    class Meta:
        model = POSSyncRecord
        fields = [
            "id",
            "store",
            "triggered_by",
            "provider",
            "external_transaction_id",
            "is_sandbox",
            "status",
            "occurred_at",
            "payload_summary",
            "reconciliation_summary",
            "error_message",
            "created_at",
        ]
        read_only_fields = fields
