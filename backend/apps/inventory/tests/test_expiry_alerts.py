"""Tests for Phase 08 SKT expiry alert engine (boundary dates and idempotency)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.catalog.models import Category, Product
from apps.inventory.expiry_service import (
    scan_all_stores_expiry_alerts,
    scan_store_expiry_alerts,
)
from apps.inventory.models import ExpiryAlert, LotBatch
from apps.stores.models import Store


@pytest.fixture
def alert_setup(db):
    """Create two stores, users across roles, categories, and products for alert tests."""
    store_a = Store.objects.create(
        name="Alert Market A",
        code="ALRT-A",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )
    store_b = Store.objects.create(
        name="Alert Market B",
        code="ALRT-B",
        timezone="Europe/Istanbul",
        warning_days=10,
        critical_days=5,
        is_active=True,
    )

    admin = User.objects.create_user(
        username="alert_admin",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="alert_manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a = User.objects.create_user(
        username="alert_staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    staff_b = User.objects.create_user(
        username="alert_staff_b",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_b,
    )

    cat_a = Category.objects.create(store=store_a, name="Süt Ürünleri")
    cat_b = Category.objects.create(store=store_b, name="Unlu Mamuller")

    product_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        name="Günlük Süt 1L",
        barcode="8690000800011",
    )
    product_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        name="Tost Ekmeği",
        barcode="8690000800022",
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "product_a": product_a,
        "product_b": product_b,
    }


def _create_lot(
    *,
    store: Store,
    product: Product,
    lot_number: str,
    expiration_date: date,
    remaining_quantity: int = 10,
    lot_status: str = LotBatch.Status.ACTIVE,
) -> LotBatch:
    return LotBatch.objects.create(
        store=store,
        product=product,
        lot_number=lot_number,
        expiration_date=expiration_date,
        initial_quantity=10,
        remaining_quantity=remaining_quantity,
        status=lot_status,
    )


@pytest.mark.django_db
def test_expiry_boundary_dates_and_lot_status_updates(alert_setup):
    """Exact 7/3/0/-1 day boundaries map to ACTIVE, WARNING, CRITICAL, EXPIRED."""
    store = alert_setup["store_a"]
    product = alert_setup["product_a"]

    # 2026-12-20 12:00 UTC -> 2026-12-20 15:00 Europe/Istanbul -> today = 2026-12-20
    scan_now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    today = date(2026, 12, 20)

    lot_8d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-8D",
        expiration_date=today + timedelta(days=8),
    )
    lot_7d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-7D",
        expiration_date=today + timedelta(days=7),
    )
    lot_4d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-4D",
        expiration_date=today + timedelta(days=4),
    )
    lot_3d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-3D",
        expiration_date=today + timedelta(days=3),
    )
    lot_0d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-0D",
        expiration_date=today,
    )
    lot_neg1d = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-NEG1D",
        expiration_date=today - timedelta(days=1),
    )

    result = scan_store_expiry_alerts(store, now=scan_now, actor=alert_setup["manager_a"])

    assert result.alert_date == today
    assert result.scanned_lots == 6
    assert result.alerts_created == 5
    assert result.alerts_skipped == 0

    for lot in (lot_8d, lot_7d, lot_4d, lot_3d, lot_0d, lot_neg1d):
        lot.refresh_from_db()

    assert lot_8d.status == LotBatch.Status.ACTIVE
    assert lot_7d.status == LotBatch.Status.WARNING
    assert lot_4d.status == LotBatch.Status.WARNING
    assert lot_3d.status == LotBatch.Status.CRITICAL
    assert lot_0d.status == LotBatch.Status.CRITICAL
    assert lot_neg1d.status == LotBatch.Status.EXPIRED

    alerts_by_lot = {
        a.lot_batch_id: a for a in ExpiryAlert.objects.filter(store=store)
    }
    assert lot_8d.id not in alerts_by_lot
    assert alerts_by_lot[lot_7d.id].alert_level == ExpiryAlert.AlertLevel.WARNING
    assert alerts_by_lot[lot_7d.id].days_remaining == 7
    assert alerts_by_lot[lot_4d.id].alert_level == ExpiryAlert.AlertLevel.WARNING
    assert alerts_by_lot[lot_4d.id].days_remaining == 4
    assert alerts_by_lot[lot_3d.id].alert_level == ExpiryAlert.AlertLevel.CRITICAL
    assert alerts_by_lot[lot_3d.id].days_remaining == 3
    assert alerts_by_lot[lot_0d.id].alert_level == ExpiryAlert.AlertLevel.CRITICAL
    assert alerts_by_lot[lot_0d.id].days_remaining == 0
    assert alerts_by_lot[lot_neg1d.id].alert_level == ExpiryAlert.AlertLevel.EXPIRED
    assert alerts_by_lot[lot_neg1d.id].days_remaining == -1


@pytest.mark.django_db
def test_custom_store_thresholds_and_timezone_boundary(alert_setup):
    """Store-configured thresholds and timezone determine the alert date and level."""
    store_b = alert_setup["store_b"]  # warning=10, critical=5, Europe/Istanbul (UTC+3)
    product_b = alert_setup["product_b"]

    # 2026-12-20 22:30 UTC is already 2026-12-21 01:30 in Europe/Istanbul
    scan_now = datetime(2026, 12, 20, 22, 30, tzinfo=UTC)
    istanbul_today = date(2026, 12, 21)

    lot_10d = _create_lot(
        store=store_b,
        product=product_b,
        lot_number="LOT-B-10D",
        expiration_date=istanbul_today + timedelta(days=10),
    )
    lot_5d = _create_lot(
        store=store_b,
        product=product_b,
        lot_number="LOT-B-5D",
        expiration_date=istanbul_today + timedelta(days=5),
    )

    result = scan_store_expiry_alerts(store_b, now=scan_now)
    assert result.alert_date == istanbul_today
    assert result.alerts_created == 2

    alert_10 = ExpiryAlert.objects.get(lot_batch=lot_10d)
    alert_5 = ExpiryAlert.objects.get(lot_batch=lot_5d)
    assert alert_10.alert_level == ExpiryAlert.AlertLevel.WARNING
    assert alert_10.alert_date == istanbul_today
    assert alert_5.alert_level == ExpiryAlert.AlertLevel.CRITICAL
    assert alert_5.alert_date == istanbul_today


@pytest.mark.django_db
def test_depleted_and_quarantined_lots_are_excluded(alert_setup):
    """Depleted (qty=0) and quarantined lots must not generate expiry alerts."""
    store = alert_setup["store_a"]
    product = alert_setup["product_a"]
    scan_now = datetime(2026, 12, 20, 12, 0, tzinfo=UTC)
    today = date(2026, 12, 20)

    _create_lot(
        store=store,
        product=product,
        lot_number="LOT-DEPLETED",
        expiration_date=today + timedelta(days=1),
        remaining_quantity=0,
        lot_status=LotBatch.Status.DEPLETED,
    )
    _create_lot(
        store=store,
        product=product,
        lot_number="LOT-QUARANTINED",
        expiration_date=today + timedelta(days=1),
        remaining_quantity=5,
        lot_status=LotBatch.Status.QUARANTINED,
    )

    result = scan_store_expiry_alerts(store, now=scan_now)
    assert result.scanned_lots == 0
    assert result.alerts_created == 0
    assert ExpiryAlert.objects.filter(store=store).count() == 0


@pytest.mark.django_db
def test_scan_idempotency_same_day_and_escalation_next_day(alert_setup):
    """Repeat scan on same day creates no duplicates; later escalation creates a new alert."""
    store = alert_setup["store_a"]
    product = alert_setup["product_a"]

    day_1 = datetime(2026, 12, 20, 10, 0, tzinfo=UTC)
    exp_date = date(2026, 12, 27)  # 7 days from Dec 20 -> WARNING
    lot = _create_lot(
        store=store,
        product=product,
        lot_number="LOT-IDEMP",
        expiration_date=exp_date,
    )

    first = scan_store_expiry_alerts(store, now=day_1)
    assert first.alerts_created == 1
    assert first.alerts_skipped == 0
    assert ExpiryAlert.objects.filter(lot_batch=lot).count() == 1

    # Second run same day (later hour in same Istanbul date)
    same_day_later = datetime(2026, 12, 20, 18, 0, tzinfo=UTC)
    second = scan_store_expiry_alerts(store, now=same_day_later)
    assert second.alerts_created == 0
    assert second.alerts_skipped == 1
    assert ExpiryAlert.objects.filter(lot_batch=lot).count() == 1

    # 4 days later (Dec 24 -> 3 days remaining -> CRITICAL)
    day_5 = datetime(2026, 12, 24, 10, 0, tzinfo=UTC)
    escalated = scan_store_expiry_alerts(store, now=day_5)
    assert escalated.alerts_created == 1
    assert escalated.status_updated_lots == 1
    assert ExpiryAlert.objects.filter(lot_batch=lot).count() == 2
    assert ExpiryAlert.objects.filter(
        lot_batch=lot, alert_level=ExpiryAlert.AlertLevel.CRITICAL
    ).exists()


@pytest.mark.django_db
def test_scan_all_stores_skips_inactive_stores(alert_setup):
    """scan_all_stores_expiry_alerts processes active stores only."""
    store_b = alert_setup["store_b"]
    store_b.is_active = False
    store_b.save(update_fields=["is_active"])

    today = date(2026, 12, 20)
    _create_lot(
        store=alert_setup["store_a"],
        product=alert_setup["product_a"],
        lot_number="LOT-ACT-A",
        expiration_date=today + timedelta(days=2),
    )
    _create_lot(
        store=store_b,
        product=alert_setup["product_b"],
        lot_number="LOT-INACT-B",
        expiration_date=today + timedelta(days=2),
    )

    results = scan_all_stores_expiry_alerts(now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    assert len(results) == 1
    assert results[0].store_id == alert_setup["store_a"].id
    assert ExpiryAlert.objects.filter(store=store_b).count() == 0


@pytest.mark.django_db
def test_expiry_alert_api_list_acknowledge_scan_and_rbac(alert_setup):
    """Verify store isolation, RBAC, acknowledge idempotency, and audit logging on alert APIs."""
    store_a = alert_setup["store_a"]
    store_b = alert_setup["store_b"]
    today = date(2026, 12, 20)

    lot_a = _create_lot(
        store=store_a,
        product=alert_setup["product_a"],
        lot_number="LOT-API-A",
        expiration_date=today + timedelta(days=2),
    )
    lot_b = _create_lot(
        store=store_b,
        product=alert_setup["product_b"],
        lot_number="LOT-API-B",
        expiration_date=today + timedelta(days=2),
    )

    scan_store_expiry_alerts(store_a, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))
    scan_store_expiry_alerts(store_b, now=datetime(2026, 12, 20, 12, 0, tzinfo=UTC))

    alert_a = ExpiryAlert.objects.get(lot_batch=lot_a)
    alert_b = ExpiryAlert.objects.get(lot_batch=lot_b)

    client = APIClient()

    # STAFF in store A can list only store A alerts
    client.force_authenticate(user=alert_setup["staff_a"])
    list_res = client.get(reverse("expiry-alert-list"), {"is_acknowledged": "false"})
    assert list_res.status_code == status.HTTP_200_OK
    assert list_res.data["count"] == 1
    assert list_res.data["results"][0]["id"] == alert_a.id

    # STAFF in store A cannot trigger manual scan
    scan_forbidden = client.post(reverse("expiry-alert-scan"), {}, format="json")
    assert scan_forbidden.status_code == status.HTTP_403_FORBIDDEN

    # STAFF in store A cannot acknowledge store B alert
    ack_forbidden = client.post(
        reverse("expiry-alert-acknowledge", kwargs={"pk": alert_b.id}), {}, format="json"
    )
    assert ack_forbidden.status_code == status.HTTP_403_FORBIDDEN

    # STAFF in store A can acknowledge store A alert (and repeat is idempotent)
    ack_ok = client.post(
        reverse("expiry-alert-acknowledge", kwargs={"pk": alert_a.id}), {}, format="json"
    )
    assert ack_ok.status_code == status.HTTP_200_OK
    assert ack_ok.data["is_acknowledged"] is True
    assert ack_ok.data["acknowledged_by"] == alert_setup["staff_a"].id
    assert AuditLog.objects.filter(
        action="EXPIRY_ALERT_ACKNOWLEDGED",
        entity_type="ExpiryAlert",
        entity_id=str(alert_a.id),
    ).count() == 1

    ack_repeat = client.post(
        reverse("expiry-alert-acknowledge", kwargs={"pk": alert_a.id}), {}, format="json"
    )
    assert ack_repeat.status_code == status.HTTP_200_OK
    assert AuditLog.objects.filter(
        action="EXPIRY_ALERT_ACKNOWLEDGED",
        entity_type="ExpiryAlert",
        entity_id=str(alert_a.id),
    ).count() == 1

    # MANAGER in store A can trigger scan for store A
    client.force_authenticate(user=alert_setup["manager_a"])
    scan_ok = client.post(reverse("expiry-alert-scan"), {}, format="json")
    assert scan_ok.status_code == status.HTTP_200_OK
    assert len(scan_ok.data["results"]) == 1
    assert scan_ok.data["results"][0]["store"] == store_a.id


@pytest.mark.django_db
def test_scan_expiry_alerts_management_command(alert_setup):
    """Management command runs scan for all stores or a specific --store-code."""
    store_a = alert_setup["store_a"]
    _create_lot(
        store=store_a,
        product=alert_setup["product_a"],
        lot_number="LOT-CMD-1",
        expiration_date=date(2026, 12, 22),
    )

    out = StringIO()
    call_command("scan_expiry_alerts", store_code=store_a.code, stdout=out)
    assert "Scanned 1 store(s)" in out.getvalue()

    with pytest.raises(CommandError):
        call_command("scan_expiry_alerts", store_code="NON-EXISTENT")
