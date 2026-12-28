"""Serializers for RafTakip inventory lots and stock movements."""

from __future__ import annotations

from rest_framework import serializers

from apps.catalog.models import Product
from apps.inventory.models import ExpiryAlert, LotBatch, StockMovement
from apps.inventory.services import adjust_lot_stock, fefo_stock_out, intake_lot
from apps.stores.models import Store


class LotBatchSerializer(serializers.ModelSerializer):
    """Read serializer for lot/batch records."""

    product_name = serializers.CharField(source="product.name", read_only=True)
    barcode = serializers.CharField(source="product.barcode", read_only=True)
    unit = serializers.CharField(source="product.unit", read_only=True)

    class Meta:
        model = LotBatch
        fields = [
            "id",
            "store",
            "product",
            "product_name",
            "barcode",
            "unit",
            "lot_number",
            "expiration_date",
            "received_at",
            "initial_quantity",
            "remaining_quantity",
            "status",
            "created_by",
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields


class StockMovementSerializer(serializers.ModelSerializer):
    """Read serializer for immutable stock movement ledger entries."""

    lot_number = serializers.CharField(source="lot_batch.lot_number", read_only=True)
    product_id = serializers.IntegerField(source="lot_batch.product_id", read_only=True)
    barcode = serializers.CharField(source="lot_batch.product.barcode", read_only=True)

    class Meta:
        model = StockMovement
        fields = [
            "id",
            "store",
            "lot_batch",
            "lot_number",
            "product_id",
            "barcode",
            "movement_type",
            "quantity",
            "reason",
            "performed_by",
            "created_at",
        ]
        read_only_fields = fields


class LotIntakeSerializer(serializers.Serializer):
    """Input serializer for accepting a new product lot/batch into inventory."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )
    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.select_related("store").all(),
        required=False,
        allow_null=True,
    )
    barcode = serializers.CharField(max_length=128, required=False, allow_blank=True)
    lot_number = serializers.CharField(max_length=64)
    expiration_date = serializers.DateField()
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    received_at = serializers.DateTimeField(required=False, allow_null=True)

    def create(self, validated_data):
        actor = self.context["request"].user
        return intake_lot(
            actor=actor,
            store=validated_data.get("store"),
            product=validated_data.get("product"),
            barcode=validated_data.get("barcode"),
            lot_number=validated_data["lot_number"],
            expiration_date=validated_data["expiration_date"],
            quantity=validated_data["quantity"],
            reason=validated_data.get("reason", ""),
            received_at=validated_data.get("received_at"),
        )


class FefoStockOutSerializer(serializers.Serializer):
    """Input serializer for atomic FEFO stock-out across product lots."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.all(),
        required=False,
        allow_null=True,
    )
    product = serializers.PrimaryKeyRelatedField(
        queryset=Product.objects.select_related("store").all(),
        required=False,
        allow_null=True,
    )
    barcode = serializers.CharField(max_length=128, required=False, allow_blank=True)
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")

    def create(self, validated_data):
        actor = self.context["request"].user
        return fefo_stock_out(
            actor=actor,
            store=validated_data.get("store"),
            product=validated_data.get("product"),
            barcode=validated_data.get("barcode"),
            quantity=validated_data["quantity"],
            reason=validated_data.get("reason", ""),
        )


class LotAdjustmentSerializer(serializers.Serializer):
    """Input serializer for authorized stock adjustment or waste on a lot batch."""

    direction = serializers.ChoiceField(
        choices=[("INCREASE", "Increase"), ("DECREASE", "Decrease")],
        default="DECREASE",
    )
    movement_type = serializers.ChoiceField(
        choices=[
            (StockMovement.MovementType.ADJUSTMENT, "Adjustment"),
            (StockMovement.MovementType.WASTE, "Waste / Quarantine"),
        ],
        default=StockMovement.MovementType.ADJUSTMENT,
    )
    quantity = serializers.IntegerField(min_value=1)
    reason = serializers.CharField(max_length=255)

    def create(self, validated_data):
        actor = self.context["request"].user
        lot_batch = self.context["lot_batch"]
        return adjust_lot_stock(
            actor=actor,
            lot_batch=lot_batch,
            direction=validated_data["direction"],
            movement_type=validated_data["movement_type"],
            quantity=validated_data["quantity"],
            reason=validated_data["reason"],
        )


class ExpiryAlertSerializer(serializers.ModelSerializer):
    """Read serializer for daily SKT expiry alerts."""

    product_id = serializers.IntegerField(source="lot_batch.product_id", read_only=True)
    product_name = serializers.CharField(source="lot_batch.product.name", read_only=True)
    barcode = serializers.CharField(source="lot_batch.product.barcode", read_only=True)
    lot_number = serializers.CharField(source="lot_batch.lot_number", read_only=True)
    expiration_date = serializers.DateField(source="lot_batch.expiration_date", read_only=True)
    remaining_quantity = serializers.IntegerField(
        source="lot_batch.remaining_quantity", read_only=True
    )

    class Meta:
        model = ExpiryAlert
        fields = [
            "id",
            "store",
            "lot_batch",
            "product_id",
            "product_name",
            "barcode",
            "lot_number",
            "expiration_date",
            "remaining_quantity",
            "alert_level",
            "alert_date",
            "days_remaining",
            "idempotency_key",
            "is_acknowledged",
            "acknowledged_by",
            "acknowledged_at",
            "created_at",
        ]
        read_only_fields = fields


class ExpiryScanRequestSerializer(serializers.Serializer):
    """Optional target store for manual expiry scan by ADMIN."""

    store = serializers.PrimaryKeyRelatedField(
        queryset=Store.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
