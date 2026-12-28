"""LotBatch and StockMovement models for FEFO inventory tracking."""

from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.utils import timezone


class LotBatch(models.Model):
    """Tracks a specific product lot/batch with expiration date and remaining stock."""

    class Status(models.TextChoices):
        ACTIVE = "ACTIVE", "Active"
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"
        EXPIRED = "EXPIRED", "Expired"
        DEPLETED = "DEPLETED", "Depleted"
        QUARANTINED = "QUARANTINED", "Quarantined"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="lot_batches",
    )
    product = models.ForeignKey(
        "catalog.Product",
        on_delete=models.PROTECT,
        related_name="lot_batches",
    )
    lot_number = models.CharField(max_length=64)
    expiration_date = models.DateField(db_index=True)
    received_at = models.DateTimeField(default=timezone.now)
    initial_quantity = models.PositiveIntegerField()
    remaining_quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="created_lot_batches",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "lot batches"
        ordering = ["expiration_date", "received_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["store", "product", "lot_number", "expiration_date"],
                name="uq_lot_store_product_lot_exp",
            ),
            models.CheckConstraint(
                condition=Q(initial_quantity__gt=0),
                name="ck_lot_initial_qty_gt_zero",
            ),
            models.CheckConstraint(
                condition=Q(remaining_quantity__gte=0)
                & Q(remaining_quantity__lte=F("initial_quantity")),
                name="ck_lot_remaining_lte_initial",
            ),
        ]
        indexes = [
            models.Index(
                fields=["store", "product", "expiration_date", "received_at", "id"],
                name="idx_lot_fefo_lookup",
            ),
            models.Index(
                fields=["store", "status", "expiration_date"],
                name="idx_lot_store_status_exp",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.product_id} | LOT:{self.lot_number} | SKT:{self.expiration_date}"


class StockMovement(models.Model):
    """Immutable ledger of stock quantity changes for a lot batch."""

    class MovementType(models.TextChoices):
        INTAKE = "INTAKE", "Intake"
        FEFO_OUT = "FEFO_OUT", "FEFO Out"
        ADJUSTMENT = "ADJUSTMENT", "Adjustment"
        WASTE = "WASTE", "Waste / Quarantine"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    lot_batch = models.ForeignKey(
        LotBatch,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    movement_type = models.CharField(
        max_length=16,
        choices=MovementType.choices,
        db_index=True,
    )
    quantity = models.PositiveIntegerField()
    reason = models.CharField(max_length=255, blank=True, default="")
    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="stock_movements",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(quantity__gt=0),
                name="ck_movement_qty_gt_zero",
            ),
        ]
        indexes = [
            models.Index(fields=["store", "created_at"], name="idx_movement_store_created"),
            models.Index(fields=["lot_batch", "created_at"], name="idx_movement_lot_created"),
        ]

    def __str__(self) -> str:
        return f"{self.movement_type} ({self.quantity}) on lot {self.lot_batch_id}"


class ExpiryAlert(models.Model):
    """Idempotent daily expiry alert generated for a lot batch."""

    class AlertLevel(models.TextChoices):
        WARNING = "WARNING", "Warning"
        CRITICAL = "CRITICAL", "Critical"
        EXPIRED = "EXPIRED", "Expired"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="expiry_alerts",
    )
    lot_batch = models.ForeignKey(
        LotBatch,
        on_delete=models.PROTECT,
        related_name="expiry_alerts",
    )
    alert_level = models.CharField(
        max_length=16,
        choices=AlertLevel.choices,
        db_index=True,
    )
    alert_date = models.DateField(db_index=True)
    days_remaining = models.IntegerField()
    idempotency_key = models.CharField(max_length=128, unique=True)
    is_acknowledged = models.BooleanField(default=False, db_index=True)
    acknowledged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="acknowledged_expiry_alerts",
    )
    acknowledged_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-alert_date", "days_remaining", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["lot_batch", "alert_level", "alert_date"],
                name="uq_expiry_alert_lot_level_date",
            ),
        ]
        indexes = [
            models.Index(
                fields=["store", "alert_date", "alert_level"],
                name="idx_alert_store_date_level",
            ),
            models.Index(
                fields=["store", "is_acknowledged", "alert_date"],
                name="idx_alert_store_ack_date",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.alert_level} ({self.alert_date}) -> lot {self.lot_batch_id}"
