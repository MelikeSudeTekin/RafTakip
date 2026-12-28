"""Business logic services for RafTakip lot/batch intake and inventory tracking."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import record_audit_log
from apps.catalog.models import Product
from apps.catalog.services import normalize_barcode, normalize_text, resolve_target_store
from apps.inventory.models import LotBatch, StockMovement
from apps.stores.models import Store


def get_store_today(store: Store, now: datetime | None = None) -> date:
    """Return the current calendar date in the store's configured timezone."""
    current_dt = now or timezone.now()
    try:
        tz = ZoneInfo(store.timezone)
    except ZoneInfoNotFoundError:
        tz = ZoneInfo("UTC")
    return current_dt.astimezone(tz).date()


def compute_lot_status(
    *,
    expiration_date: date,
    store: Store,
    reference_date: date | None = None,
) -> str:
    """Determine initial LotBatch status from store expiry thresholds."""
    today = reference_date or get_store_today(store)
    days_remaining = (expiration_date - today).days
    if days_remaining < 0:
        return LotBatch.Status.EXPIRED
    if days_remaining <= store.critical_days:
        return LotBatch.Status.CRITICAL
    if days_remaining <= store.warning_days:
        return LotBatch.Status.WARNING
    return LotBatch.Status.ACTIVE


def _resolve_store_product(
    *,
    actor: User,
    target_store: Store,
    product: Product | None = None,
    barcode: str | None = None,
    require_active: bool = True,
) -> Product:
    """Resolve and validate a product (by ID or barcode) within the target store."""
    if product is None and not barcode:
        raise ValidationError({"product": "Ürün veya barkod bilgisi zorunludur."})

    resolved_product = product
    if barcode:
        normalized_barcode = normalize_barcode(barcode)
        barcode_product = (
            Product.objects.select_related("store", "category")
            .filter(store=target_store, barcode=normalized_barcode)
            .first()
        )
        if barcode_product is None:
            raise NotFound("Bu mağazada belirtilen barkoda ait ürün bulunamadı.")
        if resolved_product is not None and resolved_product.pk != barcode_product.pk:
            raise ValidationError(
                {"barcode": "Belirtilen barkod seçilen ürün ile eşleşmiyor."}
            )
        resolved_product = barcode_product

    assert resolved_product is not None
    if resolved_product.store_id != target_store.id:
        if actor.role != User.Role.ADMIN:
            raise PermissionDenied("Başka bir mağazanın ürünü üzerinde işlem yapamazsınız.")
        raise ValidationError({"product": "Seçilen ürün hedef mağazaya ait değil."})
    if require_active and not resolved_product.is_active:
        raise ValidationError({"product": "Pasif bir ürün üzerinde stok işlemi yapılamaz."})

    return resolved_product


@transaction.atomic
def intake_lot(
    *,
    actor: User,
    lot_number: str,
    expiration_date: date,
    quantity: int,
    product: Product | None = None,
    barcode: str | None = None,
    store: Store | None = None,
    reason: str = "",
    received_at: datetime | None = None,
) -> tuple[LotBatch, StockMovement]:
    """Create a new LotBatch and its initial INTAKE StockMovement atomically."""
    effective_store = store
    if effective_store is None and actor.role == User.Role.ADMIN and product is not None:
        effective_store = product.store

    target_store = resolve_target_store(actor, effective_store)
    resolved_product = _resolve_store_product(
        actor=actor,
        target_store=target_store,
        product=product,
        barcode=barcode,
        require_active=True,
    )

    normalized_lot = normalize_text(lot_number)
    if not normalized_lot:
        raise ValidationError({"lot_number": "LOT numarası boş olamaz."})
    if len(normalized_lot) > 64:
        raise ValidationError({"lot_number": "LOT numarası en fazla 64 karakter olabilir."})

    if quantity is None or quantity <= 0:
        raise ValidationError({"quantity": "Kabul adedi 0'dan büyük tam sayı olmalıdır."})

    intake_time = received_at or timezone.now()
    store_today = get_store_today(target_store, now=intake_time)
    if expiration_date < store_today:
        raise ValidationError(
            {
                "expiration_date": (
                    "Son kullanma tarihi geçmiş ürün normal parti kabulü ile eklenemez."
                )
            }
        )

    status = compute_lot_status(
        expiration_date=expiration_date,
        store=target_store,
        reference_date=store_today,
    )

    duplicate_exists = LotBatch.objects.filter(
        store=target_store,
        product=resolved_product,
        lot_number=normalized_lot,
        expiration_date=expiration_date,
    ).exists()
    if duplicate_exists:
        raise ValidationError(
            {
                "lot_number": (
                    "Bu ürün, LOT numarası ve son kullanma tarihi için parti kaydı zaten mevcut."
                )
            }
        )

    try:
        lot_batch = LotBatch.objects.create(
            store=target_store,
            product=resolved_product,
            lot_number=normalized_lot,
            expiration_date=expiration_date,
            received_at=intake_time,
            initial_quantity=quantity,
            remaining_quantity=quantity,
            status=status,
            created_by=actor,
        )
    except IntegrityError as exc:
        raise ValidationError(
            {
                "lot_number": (
                    "Bu ürün, LOT numarası ve son kullanma tarihi için parti kaydı zaten mevcut."
                )
            }
        ) from exc

    normalized_reason = normalize_text(reason) if reason else "Parti kabulü"
    movement = StockMovement.objects.create(
        store=target_store,
        lot_batch=lot_batch,
        movement_type=StockMovement.MovementType.INTAKE,
        quantity=quantity,
        reason=normalized_reason,
        performed_by=actor,
    )
    record_audit_log(
        store=target_store,
        actor=actor,
        action="LOT_INTAKE",
        entity_type="LotBatch",
        entity_id=lot_batch.pk,
        metadata={
            "product_id": resolved_product.pk,
            "barcode": resolved_product.barcode,
            "lot_number": lot_batch.lot_number,
            "expiration_date": lot_batch.expiration_date.isoformat(),
            "quantity": quantity,
            "status": lot_batch.status,
            "movement_id": movement.pk,
            "reason": normalized_reason,
        },
    )
    return lot_batch, movement


@transaction.atomic
def fefo_stock_out(
    *,
    actor: User,
    quantity: int,
    product: Product | None = None,
    barcode: str | None = None,
    store: Store | None = None,
    reason: str = "",
) -> tuple[list[LotBatch], list[StockMovement]]:
    """Deduct stock atomically in deterministic FEFO order across non-expired lots."""
    if quantity is None or isinstance(quantity, bool) or quantity <= 0:
        raise ValidationError({"quantity": "Çıkış adedi 0'dan büyük tam sayı olmalıdır."})

    effective_store = store
    if effective_store is None and actor.role == User.Role.ADMIN and product is not None:
        effective_store = product.store

    target_store = resolve_target_store(actor, effective_store)
    resolved_product = _resolve_store_product(
        actor=actor,
        target_store=target_store,
        product=product,
        barcode=barcode,
        require_active=True,
    )

    store_today = get_store_today(target_store)
    eligible_lots = list(
        LotBatch.objects.select_for_update()
        .select_related("store", "product")
        .filter(
            store=target_store,
            product=resolved_product,
            remaining_quantity__gt=0,
            expiration_date__gte=store_today,
        )
        .exclude(
            status__in=[
                LotBatch.Status.EXPIRED,
                LotBatch.Status.DEPLETED,
                LotBatch.Status.QUARANTINED,
            ]
        )
        .order_by("expiration_date", "received_at", "id")
    )

    total_available = sum(lot.remaining_quantity for lot in eligible_lots)
    if total_available < quantity:
        raise ValidationError(
            {
                "quantity": (
                    f"Yetersiz kullanılabilir stok. Mevcut FEFO stok: {total_available}."
                )
            }
        )

    normalized_reason = normalize_text(reason) if reason else "FEFO stok çıkışı"
    remaining_to_deduct = quantity
    updated_lots: list[LotBatch] = []
    created_movements: list[StockMovement] = []

    for lot in eligible_lots:
        if remaining_to_deduct <= 0:
            break
        deduct = min(remaining_to_deduct, lot.remaining_quantity)
        lot.remaining_quantity -= deduct
        if lot.remaining_quantity == 0:
            lot.status = LotBatch.Status.DEPLETED
        lot.save(update_fields=["remaining_quantity", "status", "updated_at"])

        movement = StockMovement.objects.create(
            store=target_store,
            lot_batch=lot,
            movement_type=StockMovement.MovementType.FEFO_OUT,
            quantity=deduct,
            reason=normalized_reason,
            performed_by=actor,
        )
        updated_lots.append(lot)
        created_movements.append(movement)
        remaining_to_deduct -= deduct

    record_audit_log(
        store=target_store,
        actor=actor,
        action="FEFO_STOCK_OUT",
        entity_type="Product",
        entity_id=resolved_product.pk,
        metadata={
            "product_id": resolved_product.pk,
            "barcode": resolved_product.barcode,
            "total_quantity": quantity,
            "reason": normalized_reason,
            "affected_lots": [
                {
                    "lot_id": lot.pk,
                    "lot_number": lot.lot_number,
                    "deducted": movement.quantity,
                    "remaining_quantity": lot.remaining_quantity,
                    "status": lot.status,
                    "movement_id": movement.pk,
                }
                for lot, movement in zip(updated_lots, created_movements, strict=True)
            ],
        },
    )
    return updated_lots, created_movements


@transaction.atomic
def adjust_lot_stock(
    *,
    actor: User,
    lot_batch: LotBatch,
    direction: str,
    quantity: int,
    reason: str,
    movement_type: str = StockMovement.MovementType.ADJUSTMENT,
) -> tuple[LotBatch, StockMovement]:
    """Perform an authorized, reason-backed stock adjustment or waste movement on a lot."""
    if actor.role not in (User.Role.ADMIN, User.Role.MANAGER):
        raise PermissionDenied("Stok düzeltme işlemi için yönetici yetkisi gereklidir.")
    if actor.role != User.Role.ADMIN and lot_batch.store_id != actor.store_id:
        raise PermissionDenied("Başka bir mağazanın partisi üzerinde düzeltme yapamazsınız.")

    if quantity is None or isinstance(quantity, bool) or quantity <= 0:
        raise ValidationError({"quantity": "Düzeltme adedi 0'dan büyük tam sayı olmalıdır."})

    normalized_reason = normalize_text(reason)
    if not normalized_reason:
        raise ValidationError({"reason": "Düzeltme işlemi için açıklama (reason) zorunludur."})

    allowed_movement_types = (
        StockMovement.MovementType.ADJUSTMENT,
        StockMovement.MovementType.WASTE,
    )
    if movement_type not in allowed_movement_types:
        raise ValidationError({"movement_type": "Geçersiz düzeltme hareket tipi."})

    normalized_direction = direction.upper().strip()
    if normalized_direction not in ("INCREASE", "DECREASE"):
        raise ValidationError({"direction": "Yön 'INCREASE' veya 'DECREASE' olmalıdır."})
    if movement_type == StockMovement.MovementType.WASTE and normalized_direction != "DECREASE":
        raise ValidationError(
            {"direction": "Fire/karantina (WASTE) hareketi yalnızca stok azaltabilir."}
        )

    locked_lot = (
        LotBatch.objects.select_for_update()
        .select_related("store", "product")
        .get(pk=lot_batch.pk)
    )
    previous_remaining = locked_lot.remaining_quantity
    previous_status = locked_lot.status

    if normalized_direction == "DECREASE":
        if locked_lot.remaining_quantity < quantity:
            raise ValidationError(
                {"quantity": "Düzeltme miktarı mevcut kalan stoktan büyük olamaz."}
            )
        locked_lot.remaining_quantity -= quantity
        if locked_lot.remaining_quantity == 0:
            locked_lot.status = LotBatch.Status.DEPLETED
    else:
        if locked_lot.remaining_quantity + quantity > locked_lot.initial_quantity:
            raise ValidationError(
                {
                    "quantity": (
                        "Düzeltme sonrası kalan stok, partinin başlangıç miktarını aşamaz."
                    )
                }
            )
        locked_lot.remaining_quantity += quantity
        if locked_lot.status == LotBatch.Status.DEPLETED and locked_lot.remaining_quantity > 0:
            locked_lot.status = compute_lot_status(
                expiration_date=locked_lot.expiration_date,
                store=locked_lot.store,
            )

    locked_lot.save(update_fields=["remaining_quantity", "status", "updated_at"])

    movement = StockMovement.objects.create(
        store=locked_lot.store,
        lot_batch=locked_lot,
        movement_type=movement_type,
        quantity=quantity,
        reason=f"[{normalized_direction}] {normalized_reason}"[:255],
        performed_by=actor,
    )
    audit_action = (
        "STOCK_WASTE"
        if movement_type == StockMovement.MovementType.WASTE
        else "STOCK_ADJUSTMENT"
    )
    record_audit_log(
        store=locked_lot.store,
        actor=actor,
        action=audit_action,
        entity_type="LotBatch",
        entity_id=locked_lot.pk,
        metadata={
            "product_id": locked_lot.product_id,
            "barcode": locked_lot.product.barcode,
            "lot_number": locked_lot.lot_number,
            "direction": normalized_direction,
            "quantity": quantity,
            "previous_remaining": previous_remaining,
            "new_remaining": locked_lot.remaining_quantity,
            "previous_status": previous_status,
            "new_status": locked_lot.status,
            "movement_id": movement.pk,
            "reason": normalized_reason,
        },
    )
    return locked_lot, movement
