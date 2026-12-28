"""Domain services for OCR human-verification drafts and POS sandbox reconciliation."""

from __future__ import annotations

from datetime import date, datetime

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from apps.accounts.models import User
from apps.audit.services import record_audit_log
from apps.catalog.models import Product
from apps.catalog.services import normalize_text, resolve_target_store
from apps.integrations.models import OCRScanDraft, POSSyncRecord
from apps.integrations.ocr_adapter import BaseOCRAdapter, HeuristicOCRPrototypeAdapter
from apps.integrations.pos_adapter import BasePOSAdapter, SandboxPOSAdapter
from apps.inventory.models import LotBatch, StockMovement
from apps.inventory.services import fefo_stock_out, intake_lot
from apps.stores.models import Store


def _ensure_store_scope(actor: User, store_id: int) -> None:
    if actor.role != User.Role.ADMIN and actor.store_id != store_id:
        raise PermissionDenied("Başka bir mağazanın entegrasyon kaydına erişemezsiniz.")


@transaction.atomic
def create_ocr_draft(
    *,
    actor: User,
    raw_text: str,
    image_name: str = "",
    store: Store | None = None,
    adapter: BaseOCRAdapter | None = None,
) -> OCRScanDraft:
    """Run prototype OCR extraction and save a draft requiring human verification."""
    target_store = resolve_target_store(actor, store)
    ocr_adapter = adapter or HeuristicOCRPrototypeAdapter()
    candidate = ocr_adapter.extract_candidates(
        raw_text=raw_text,
        image_name=normalize_text(image_name),
    )

    draft = OCRScanDraft.objects.create(
        store=target_store,
        created_by=actor,
        adapter_name=candidate.adapter_name,
        is_prototype=candidate.is_prototype,
        image_name=normalize_text(image_name)[:255],
        raw_text=(raw_text or "").strip()[:2000],
        extracted_barcode=candidate.extracted_barcode[:64],
        extracted_lot_number=candidate.extracted_lot_number[:64],
        extracted_expiration_date=candidate.extracted_expiration_date,
        confidence_score=candidate.confidence_score,
        warnings=candidate.warnings,
        status=OCRScanDraft.Status.PENDING_VERIFICATION,
    )

    record_audit_log(
        store=target_store,
        actor=actor,
        action="OCR_DRAFT_CREATED",
        entity_type="OCRScanDraft",
        entity_id=draft.pk,
        metadata={
            "adapter_name": draft.adapter_name,
            "is_prototype": draft.is_prototype,
            "confidence_score": draft.confidence_score,
            "has_barcode": bool(draft.extracted_barcode),
            "has_lot": bool(draft.extracted_lot_number),
            "has_expiration_date": draft.extracted_expiration_date is not None,
        },
    )
    return draft


@transaction.atomic
def confirm_ocr_draft(
    *,
    actor: User,
    draft: OCRScanDraft,
    lot_number: str,
    expiration_date: date,
    quantity: int,
    product: Product | None = None,
    barcode: str | None = None,
    reason: str = "",
) -> tuple[OCRScanDraft, LotBatch, StockMovement]:
    """Confirm human-verified OCR values and commit a LotBatch via intake_lot."""
    locked_draft = (
        OCRScanDraft.objects.select_for_update()
        .select_related("store")
        .get(pk=draft.pk)
    )
    _ensure_store_scope(actor, locked_draft.store_id)

    if locked_draft.status != OCRScanDraft.Status.PENDING_VERIFICATION:
        raise ValidationError({"status": "Yalnızca doğrulama bekleyen OCR taslağı onaylanabilir."})

    lot_batch, movement = intake_lot(
        actor=actor,
        lot_number=lot_number,
        expiration_date=expiration_date,
        quantity=quantity,
        product=product,
        barcode=barcode,
        store=locked_draft.store,
        reason=reason or f"OCR taslak #{locked_draft.pk} insan doğrulaması ile kabul",
    )

    locked_draft.status = OCRScanDraft.Status.CONFIRMED
    locked_draft.verified_by = actor
    locked_draft.verified_at = timezone.now()
    locked_draft.confirmed_lot_batch = lot_batch
    locked_draft.save(
        update_fields=[
            "status",
            "verified_by",
            "verified_at",
            "confirmed_lot_batch",
            "updated_at",
        ]
    )

    record_audit_log(
        store=locked_draft.store,
        actor=actor,
        action="OCR_DRAFT_CONFIRMED",
        entity_type="OCRScanDraft",
        entity_id=locked_draft.pk,
        metadata={
            "lot_batch_id": lot_batch.pk,
            "movement_id": movement.pk,
            "lot_number": lot_batch.lot_number,
            "expiration_date": lot_batch.expiration_date.isoformat(),
            "quantity": quantity,
        },
    )
    return locked_draft, lot_batch, movement


@transaction.atomic
def reject_ocr_draft(
    *,
    actor: User,
    draft: OCRScanDraft,
    rejection_reason: str = "",
) -> OCRScanDraft:
    """Reject an OCR draft without touching inventory."""
    locked_draft = (
        OCRScanDraft.objects.select_for_update()
        .select_related("store")
        .get(pk=draft.pk)
    )
    _ensure_store_scope(actor, locked_draft.store_id)

    if locked_draft.status != OCRScanDraft.Status.PENDING_VERIFICATION:
        raise ValidationError({"status": "Yalnızca doğrulama bekleyen OCR taslağı reddedilebilir."})

    cleaned_reason = normalize_text(rejection_reason)[:255]
    locked_draft.status = OCRScanDraft.Status.REJECTED
    locked_draft.verified_by = actor
    locked_draft.verified_at = timezone.now()
    locked_draft.rejection_reason = cleaned_reason
    locked_draft.save(
        update_fields=[
            "status",
            "verified_by",
            "verified_at",
            "rejection_reason",
            "updated_at",
        ]
    )

    record_audit_log(
        store=locked_draft.store,
        actor=actor,
        action="OCR_DRAFT_REJECTED",
        entity_type="OCRScanDraft",
        entity_id=locked_draft.pk,
        metadata={"rejection_reason": cleaned_reason},
    )
    return locked_draft


@transaction.atomic
def process_pos_sandbox_sale(
    *,
    actor: User,
    external_transaction_id: str,
    occurred_at: datetime,
    lines: list[dict],
    store: Store | None = None,
    adapter: BasePOSAdapter | None = None,
) -> tuple[POSSyncRecord, bool]:
    """Process a sandbox POS sale event idempotently using FEFO stock deduction.

    Returns (record, created) where created=False indicates an idempotent replay.
    """
    target_store = resolve_target_store(actor, store)
    pos_adapter = adapter or SandboxPOSAdapter()
    tx_id = normalize_text(external_transaction_id)
    if not tx_id:
        raise ValidationError({"external_transaction_id": "İşlem kimliği zorunludur."})
    if not lines:
        raise ValidationError({"lines": "En az bir satış satırı gereklidir."})

    existing = POSSyncRecord.objects.filter(
        store=target_store,
        provider=pos_adapter.provider_name,
        external_transaction_id=tx_id,
    ).first()
    if existing is not None:
        return existing, False

    event = pos_adapter.parse_sale_event(
        {
            "external_transaction_id": tx_id,
            "occurred_at": occurred_at,
            "lines": lines,
        }
    )

    reconciled_lines: list[dict] = []
    for line in event.lines:
        _, movements = fefo_stock_out(
            actor=actor,
            barcode=line.barcode,
            quantity=line.quantity,
            store=target_store,
            reason=f"POS sandbox satışı ({pos_adapter.provider_name}:{tx_id})",
        )
        reconciled_lines.append(
            {
                "barcode": line.barcode,
                "quantity": line.quantity,
                "movement_ids": [m.pk for m in movements],
                "deducted_lot_ids": [m.lot_batch_id for m in movements],
            }
        )

    ack = pos_adapter.acknowledge(event)
    record = POSSyncRecord.objects.create(
        store=target_store,
        triggered_by=actor,
        provider=pos_adapter.provider_name,
        external_transaction_id=tx_id,
        is_sandbox=ack.is_sandbox,
        status=POSSyncRecord.Status.SANDBOX_PROCESSED,
        occurred_at=event.occurred_at,
        payload_summary={
            "line_count": len(event.lines),
            "lines": [{"barcode": line.barcode, "quantity": line.quantity} for line in event.lines],
        },
        reconciliation_summary={
            "ack_message": ack.message,
            "warnings": ack.warnings,
            "reconciled_lines": reconciled_lines,
        },
    )

    record_audit_log(
        store=target_store,
        actor=actor,
        action="POS_SANDBOX_SALE_PROCESSED",
        entity_type="POSSyncRecord",
        entity_id=record.pk,
        metadata={
            "provider": record.provider,
            "external_transaction_id": record.external_transaction_id,
            "is_sandbox": record.is_sandbox,
            "line_count": len(event.lines),
        },
    )
    return record, True
