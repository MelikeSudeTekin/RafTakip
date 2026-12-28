"""Expiry alert scanning and acknowledgement services for RafTakip."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, PermissionDenied

from apps.accounts.models import User
from apps.audit.services import record_audit_log
from apps.inventory.models import ExpiryAlert, LotBatch
from apps.inventory.services import compute_lot_status, get_store_today
from apps.notifications.models import Notification
from apps.notifications.services import dispatch_notification
from apps.stores.models import Store

ALERTABLE_STATUSES = frozenset(
    {
        LotBatch.Status.WARNING,
        LotBatch.Status.CRITICAL,
        LotBatch.Status.EXPIRED,
    }
)


@dataclass(frozen=True)
class ExpiryScanResult:
    """Summary of an expiry alert scan for a single store."""

    store_id: int
    alert_date: date
    scanned_lots: int
    status_updated_lots: int
    alerts_created: int
    alerts_skipped: int


def build_expiry_idempotency_key(
    *,
    store_id: int,
    lot_batch_id: int,
    alert_level: str,
    alert_date: date,
) -> str:
    """Build a deterministic idempotency key for a daily lot expiry alert."""
    return f"expiry:{store_id}:{lot_batch_id}:{alert_level}:{alert_date.isoformat()}"


def _get_or_create_alert(
    *,
    store: Store,
    lot: LotBatch,
    alert_level: str,
    alert_date: date,
    days_remaining: int,
) -> bool:
    """Create an ExpiryAlert idempotently; return True if newly created."""
    idempotency_key = build_expiry_idempotency_key(
        store_id=store.id,
        lot_batch_id=lot.id,
        alert_level=alert_level,
        alert_date=alert_date,
    )
    defaults = {
        "store": store,
        "lot_batch": lot,
        "alert_level": alert_level,
        "alert_date": alert_date,
        "days_remaining": days_remaining,
    }
    try:
        with transaction.atomic():
            _, created = ExpiryAlert.objects.get_or_create(
                idempotency_key=idempotency_key,
                defaults=defaults,
            )
            return created
    except IntegrityError:
        return False


@transaction.atomic
def scan_store_expiry_alerts(
    store: Store,
    *,
    now: datetime | None = None,
    actor: User | None = None,
) -> ExpiryScanResult:
    """Scan active non-depleted lots in a store, update statuses, and create alerts."""
    today = get_store_today(store, now=now)
    lots = (
        LotBatch.objects.select_for_update()
        .select_related("product")
        .filter(store=store, remaining_quantity__gt=0)
        .exclude(status__in=[LotBatch.Status.DEPLETED, LotBatch.Status.QUARANTINED])
        .order_by("expiration_date", "id")
    )
    store_managers = list(
        User.objects.filter(
            store=store,
            role=User.Role.MANAGER,
            is_active=True,
        ).order_by("id")
    )

    scanned_lots = 0
    status_updated_lots = 0
    alerts_created = 0
    alerts_skipped = 0

    for lot in lots:
        scanned_lots += 1
        new_status = compute_lot_status(
            expiration_date=lot.expiration_date,
            store=store,
            reference_date=today,
        )
        if lot.status != new_status:
            lot.status = new_status
            lot.save(update_fields=["status", "updated_at"])
            status_updated_lots += 1

        if new_status in ALERTABLE_STATUSES:
            days_remaining = (lot.expiration_date - today).days
            created = _get_or_create_alert(
                store=store,
                lot=lot,
                alert_level=new_status,
                alert_date=today,
                days_remaining=days_remaining,
            )
            if created:
                alerts_created += 1
                for manager in store_managers:
                    dispatch_notification(
                        recipient=manager,
                        store=store,
                        category=Notification.Category.EXPIRY_ALERT,
                        title=f"SKT Uyarısı ({new_status}): {lot.product.name}",
                        body=f"LOT {lot.lot_number} için kalan gün: {days_remaining}.",
                        idempotency_key=(
                            f"expiry_alert:{store.id}:{lot.id}:{new_status}"
                            f":{today.isoformat()}:user:{manager.id}"
                        ),
                        payload={
                            "lot_batch_id": lot.id,
                            "alert_level": new_status,
                            "alert_date": today.isoformat(),
                            "days_remaining": days_remaining,
                        },
                    )
            else:
                alerts_skipped += 1

    if alerts_created > 0 or status_updated_lots > 0:
        record_audit_log(
            action="EXPIRY_SCAN_COMPLETED",
            entity_type="Store",
            entity_id=store.id,
            store=store,
            actor=actor,
            metadata={
                "alert_date": today.isoformat(),
                "scanned_lots": scanned_lots,
                "status_updated_lots": status_updated_lots,
                "alerts_created": alerts_created,
                "alerts_skipped": alerts_skipped,
            },
        )

    return ExpiryScanResult(
        store_id=store.id,
        alert_date=today,
        scanned_lots=scanned_lots,
        status_updated_lots=status_updated_lots,
        alerts_created=alerts_created,
        alerts_skipped=alerts_skipped,
    )


def scan_all_stores_expiry_alerts(
    *,
    now: datetime | None = None,
    actor: User | None = None,
) -> list[ExpiryScanResult]:
    """Run expiry alert scanning across all active stores."""
    results: list[ExpiryScanResult] = []
    for store in Store.objects.filter(is_active=True).order_by("id"):
        results.append(scan_store_expiry_alerts(store, now=now, actor=actor))
    return results


@transaction.atomic
def acknowledge_expiry_alert(*, alert_id: int, actor: User) -> ExpiryAlert:
    """Acknowledge an ExpiryAlert idempotently within the actor's store scope."""
    alert = (
        ExpiryAlert.objects.select_for_update()
        .select_related("store", "lot_batch", "lot_batch__product")
        .filter(pk=alert_id)
        .first()
    )
    if alert is None:
        raise NotFound("SKT uyarısı bulunamadı.")

    if actor.role != User.Role.ADMIN and alert.store_id != actor.store_id:
        raise PermissionDenied("Başka bir mağazanın uyarısını onaylayamazsınız.")

    if not alert.is_acknowledged:
        alert.is_acknowledged = True
        alert.acknowledged_by = actor
        alert.acknowledged_at = timezone.now()
        alert.save(update_fields=["is_acknowledged", "acknowledged_by", "acknowledged_at"])
        record_audit_log(
            action="EXPIRY_ALERT_ACKNOWLEDGED",
            entity_type="ExpiryAlert",
            entity_id=alert.id,
            store=alert.store,
            actor=actor,
            metadata={
                "lot_batch_id": alert.lot_batch_id,
                "alert_level": alert.alert_level,
                "alert_date": alert.alert_date.isoformat(),
            },
        )

    return alert
