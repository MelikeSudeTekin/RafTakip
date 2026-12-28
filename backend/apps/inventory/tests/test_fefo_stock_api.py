"""Tests for Phase 06 atomic FEFO stock-out and authorized stock adjustments."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest
from django.db import OperationalError, close_old_connections
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.models import LotBatch, StockMovement
from apps.inventory.services import fefo_stock_out, get_store_today
from apps.stores.models import Store


@pytest.fixture
def fefo_setup(db):
    """Create two stores, users across roles, categories, and products for FEFO tests."""
    store_a = Store.objects.create(
        name="FEFO Market A",
        code="FEFO-A",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )
    store_b = Store.objects.create(
        name="FEFO Market B",
        code="FEFO-B",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )

    admin = User.objects.create_user(
        username="fefo_admin",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="fefo_manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    manager_b = User.objects.create_user(
        username="fefo_manager_b",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_b,
    )
    staff_a = User.objects.create_user(
        username="fefo_staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )

    cat_a = Category.objects.create(store=store_a, name="Sut Urunleri")
    cat_b = Category.objects.create(store=store_b, name="Sut Urunleri B")

    product_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        name="Gunluk Sut 1L",
        barcode="8690000000101",
        unit="ADET",
    )
    product_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        name="Gunluk Sut B 1L",
        barcode="8690000000202",
        unit="ADET",
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin,
        "manager_a": manager_a,
        "manager_b": manager_b,
        "staff_a": staff_a,
        "product_a": product_a,
        "product_b": product_b,
    }


def _auth_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_fefo_stock_out_follows_deterministic_order_and_marks_depleted(fefo_setup):
    """FEFO stock-out must deduct by expiration_date ASC, received_at ASC, id ASC."""
    store_a = fefo_setup["store_a"]
    product_a = fefo_setup["product_a"]
    staff_a = fefo_setup["staff_a"]
    today = get_store_today(store_a)
    now = timezone.now()

    lot_later_exp = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-LATER-EXP",
        expiration_date=today + timedelta(days=12),
        received_at=now - timedelta(hours=3),
        initial_quantity=5,
        remaining_quantity=5,
        status=LotBatch.Status.ACTIVE,
        created_by=staff_a,
    )
    lot_same_exp_newer = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-SAME-EXP-NEW",
        expiration_date=today + timedelta(days=5),
        received_at=now - timedelta(hours=1),
        initial_quantity=4,
        remaining_quantity=4,
        status=LotBatch.Status.WARNING,
        created_by=staff_a,
    )
    lot_same_exp_older = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-SAME-EXP-OLD",
        expiration_date=today + timedelta(days=5),
        received_at=now - timedelta(hours=2),
        initial_quantity=3,
        remaining_quantity=3,
        status=LotBatch.Status.WARNING,
        created_by=staff_a,
    )

    client = _auth_client(staff_a)
    response = client.post(
        reverse("fefo-stock-out"),
        {
            "barcode": product_a.barcode,
            "quantity": 8,
            "reason": "Kasa satisi",
        },
        format="json",
    )

    assert response.status_code == status.HTTP_200_OK
    assert response.data["total_deducted"] == 8
    assert len(response.data["movements"]) == 3

    lot_same_exp_older.refresh_from_db()
    lot_same_exp_newer.refresh_from_db()
    lot_later_exp.refresh_from_db()

    # 3 from oldest same-exp -> 4 from newer same-exp -> 1 from later-exp
    assert lot_same_exp_older.remaining_quantity == 0
    assert lot_same_exp_older.status == LotBatch.Status.DEPLETED
    assert lot_same_exp_newer.remaining_quantity == 0
    assert lot_same_exp_newer.status == LotBatch.Status.DEPLETED
    assert lot_later_exp.remaining_quantity == 4
    assert lot_later_exp.status == LotBatch.Status.ACTIVE

    movements = list(
        StockMovement.objects.filter(
            lot_batch__product=product_a,
            movement_type=StockMovement.MovementType.FEFO_OUT,
        ).order_by("id")
    )
    assert [(m.lot_batch_id, m.quantity) for m in movements] == [
        (lot_same_exp_older.id, 3),
        (lot_same_exp_newer.id, 4),
        (lot_later_exp.id, 1),
    ]


@pytest.mark.django_db
def test_fefo_excludes_expired_and_quarantined_lots_and_rolls_back_on_shortage(fefo_setup):
    """Ignore expired/quarantined lots and roll back on insufficient stock."""
    store_a = fefo_setup["store_a"]
    product_a = fefo_setup["product_a"]
    staff_a = fefo_setup["staff_a"]
    today = get_store_today(store_a)

    expired_lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-EXPIRED",
        expiration_date=today - timedelta(days=1),
        initial_quantity=10,
        remaining_quantity=10,
        status=LotBatch.Status.EXPIRED,
        created_by=staff_a,
    )
    quarantined_lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-QUARANTINE",
        expiration_date=today + timedelta(days=10),
        initial_quantity=10,
        remaining_quantity=10,
        status=LotBatch.Status.QUARANTINED,
        created_by=staff_a,
    )
    active_lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-ACTIVE",
        expiration_date=today + timedelta(days=15),
        initial_quantity=5,
        remaining_quantity=5,
        status=LotBatch.Status.ACTIVE,
        created_by=staff_a,
    )

    client = _auth_client(staff_a)
    response = client.post(
        reverse("fefo-stock-out"),
        {"product": product_a.id, "quantity": 6},
        format="json",
    )

    assert response.status_code == status.HTTP_400_BAD_REQUEST
    assert "quantity" in response.data

    expired_lot.refresh_from_db()
    quarantined_lot.refresh_from_db()
    active_lot.refresh_from_db()
    assert expired_lot.remaining_quantity == 10
    assert quarantined_lot.remaining_quantity == 10
    assert active_lot.remaining_quantity == 5
    assert (
        StockMovement.objects.filter(movement_type=StockMovement.MovementType.FEFO_OUT).count()
        == 0
    )


@pytest.mark.django_db(transaction=True)
def test_concurrent_fefo_stock_out_never_creates_negative_stock(fefo_setup):
    """Concurrent FEFO stock-out calls must never result in negative remaining_quantity."""
    store_a = fefo_setup["store_a"]
    product_a = fefo_setup["product_a"]
    staff_a = fefo_setup["staff_a"]
    today = get_store_today(store_a)

    lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-CONCURRENT",
        expiration_date=today + timedelta(days=10),
        initial_quantity=6,
        remaining_quantity=6,
        status=LotBatch.Status.ACTIVE,
        created_by=staff_a,
    )

    def _worker(_idx: int) -> str:
        close_old_connections()
        try:
            fefo_stock_out(
                actor=staff_a,
                product=product_a,
                quantity=4,
                reason="Concurrent test",
            )
            return "ok"
        except (ValidationError, OperationalError):
            return "rejected"
        finally:
            close_old_connections()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(_worker, [1, 2]))

    lot.refresh_from_db()
    assert results.count("ok") >= 1
    assert lot.remaining_quantity >= 0
    total_moved = sum(
        StockMovement.objects.filter(
            lot_batch=lot,
            movement_type=StockMovement.MovementType.FEFO_OUT,
        ).values_list("quantity", flat=True)
    )
    assert total_moved == 6 - lot.remaining_quantity
    assert lot.remaining_quantity == 2


@pytest.mark.django_db
def test_lot_adjustment_permissions_and_expired_waste_flow(fefo_setup):
    """Only store MANAGER or ADMIN can adjust/waste lots; STAFF/cross-store are forbidden."""
    store_a = fefo_setup["store_a"]
    product_a = fefo_setup["product_a"]
    staff_a = fefo_setup["staff_a"]
    manager_a = fefo_setup["manager_a"]
    manager_b = fefo_setup["manager_b"]
    today = get_store_today(store_a)

    expired_lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-EXP-WASTE",
        expiration_date=today - timedelta(days=2),
        initial_quantity=5,
        remaining_quantity=5,
        status=LotBatch.Status.EXPIRED,
        created_by=manager_a,
    )
    url = reverse("lot-adjust", kwargs={"pk": expired_lot.id})

    # STAFF cannot adjust
    staff_resp = _auth_client(staff_a).post(
        url,
        {"direction": "DECREASE", "movement_type": "WASTE", "quantity": 5, "reason": "Imha"},
        format="json",
    )
    assert staff_resp.status_code == status.HTTP_403_FORBIDDEN

    # Cross-store MANAGER cannot adjust
    cross_resp = _auth_client(manager_b).post(
        url,
        {"direction": "DECREASE", "movement_type": "WASTE", "quantity": 5, "reason": "Imha"},
        format="json",
    )
    assert cross_resp.status_code == status.HTTP_403_FORBIDDEN

    # Same-store MANAGER can waste expired lot
    ok_resp = _auth_client(manager_a).post(
        url,
        {
            "direction": "DECREASE",
            "movement_type": "WASTE",
            "quantity": 5,
            "reason": "SKT gecmis urun raftan ayrildi",
        },
        format="json",
    )
    assert ok_resp.status_code == status.HTTP_200_OK
    expired_lot.refresh_from_db()
    assert expired_lot.remaining_quantity == 0
    assert expired_lot.status == LotBatch.Status.DEPLETED
    assert ok_resp.data["movement"]["movement_type"] == StockMovement.MovementType.WASTE


@pytest.mark.django_db
def test_lot_adjustment_increase_revives_depleted_lot_and_enforces_bounds(fefo_setup):
    """INCREASE adjustment restores status when >0 and rejects exceeding initial_quantity."""
    store_a = fefo_setup["store_a"]
    product_a = fefo_setup["product_a"]
    manager_a = fefo_setup["manager_a"]
    today = get_store_today(store_a)

    lot = LotBatch.objects.create(
        store=store_a,
        product=product_a,
        lot_number="LOT-ADJ-REVIVE",
        expiration_date=today + timedelta(days=5),
        initial_quantity=5,
        remaining_quantity=0,
        status=LotBatch.Status.DEPLETED,
        created_by=manager_a,
    )
    url = reverse("lot-adjust", kwargs={"pk": lot.id})
    client = _auth_client(manager_a)

    # Exceeding initial_quantity must fail
    too_much = client.post(
        url,
        {"direction": "INCREASE", "movement_type": "ADJUSTMENT", "quantity": 6, "reason": "Sayim"},
        format="json",
    )
    assert too_much.status_code == status.HTTP_400_BAD_REQUEST

    # WASTE with INCREASE must fail
    bad_waste = client.post(
        url,
        {"direction": "INCREASE", "movement_type": "WASTE", "quantity": 1, "reason": "Hata"},
        format="json",
    )
    assert bad_waste.status_code == status.HTTP_400_BAD_REQUEST

    # Valid INCREASE revives lot to WARNING (5 days <= 7 warning_days)
    revive = client.post(
        url,
        {
            "direction": "INCREASE",
            "movement_type": "ADJUSTMENT",
            "quantity": 2,
            "reason": "Sayim duzeltmesi",
        },
        format="json",
    )
    assert revive.status_code == status.HTTP_200_OK
    lot.refresh_from_db()
    assert lot.remaining_quantity == 2
    assert lot.status == LotBatch.Status.WARNING
