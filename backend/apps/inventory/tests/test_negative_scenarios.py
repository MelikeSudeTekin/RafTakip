"""Cross-domain negative and boundary API tests for RafTakip."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.models import LotBatch
from apps.inventory.services import intake_lot
from apps.stores.models import Store


@pytest.mark.django_db
def test_unauthenticated_requests_are_rejected_across_protected_endpoints() -> None:
    """Protected API endpoints must reject unauthenticated requests with 401."""
    client = APIClient()
    protected_gets = [
        "/api/v1/auth/me/",
        "/api/v1/catalog/categories/",
        "/api/v1/catalog/products/",
        "/api/v1/inventory/lots/",
        "/api/v1/inventory/movements/",
        "/api/v1/inventory/alerts/",
        "/api/v1/tasks/",
        "/api/v1/audit/logs/",
    ]
    for url in protected_gets:
        response = client.get(url)
        assert response.status_code == 401, f"Expected 401 for {url}, got {response.status_code}"


@pytest.mark.django_db
def test_staff_cannot_perform_manager_or_admin_operations() -> None:
    """STAFF users must receive 403 on manager/admin-only endpoints."""
    store = Store.objects.create(name="Negatif Market", code="NEG-01")
    staff = User.objects.create_user(
        username="neg_staff",
        password="TestPassword123!",
        role=User.Role.STAFF,
        store=store,
    )
    manager = User.objects.create_user(
        username="neg_manager",
        password="TestPassword123!",
        role=User.Role.MANAGER,
        store=store,
    )
    category = Category.objects.create(store=store, name="Icecek")
    product = Product.objects.create(
        store=store,
        category=category,
        barcode="8690000000116",
        name="Maden Suyu",
    )
    lot, _ = intake_lot(
        actor=manager,
        store=store,
        product=product,
        lot_number="LOT-NEG-1",
        expiration_date=timezone.localdate() + timedelta(days=10),
        quantity=10,
    )

    client = APIClient()
    client.force_authenticate(user=staff)

    assert (
        client.post(
            "/api/v1/catalog/products/",
            {
                "category": category.id,
                "barcode": "8690000000123",
                "name": "Yeni Urun",
            },
            format="json",
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/inventory/lots/{lot.id}/adjust/",
            {
                "direction": "DECREASE",
                "movement_type": "ADJUSTMENT",
                "quantity": 1,
                "reason": "Test",
            },
            format="json",
        ).status_code
        == 403
    )
    assert client.post("/api/v1/inventory/alerts/scan/", {}, format="json").status_code == 403
    assert (
        client.post(
            "/api/v1/tasks/",
            {
                "lot_batch": lot.id,
                "task_type": "CHECK",
                "assigned_to": staff.id,
            },
            format="json",
        ).status_code
        == 403
    )
    assert client.get("/api/v1/audit/logs/").status_code == 403


@pytest.mark.django_db
def test_cross_store_isolation_and_fefo_negative_boundaries() -> None:
    """Managers cannot access another store's lots, and FEFO rejects invalid/insufficient stock."""
    store_a = Store.objects.create(name="Magaza A", code="ISO-A")
    store_b = Store.objects.create(name="Magaza B", code="ISO-B")
    manager_a = User.objects.create_user(
        username="iso_mgr_a",
        password="TestPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    manager_b = User.objects.create_user(
        username="iso_mgr_b",
        password="TestPassword123!",
        role=User.Role.MANAGER,
        store=store_b,
    )
    cat_b = Category.objects.create(store=store_b, name="Sut")
    prod_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        barcode="8690000000215",
        name="Ayran 300ml",
    )
    lot_b, _ = intake_lot(
        actor=manager_b,
        store=store_b,
        product=prod_b,
        lot_number="LOT-B-1",
        expiration_date=timezone.localdate() + timedelta(days=5),
        quantity=5,
    )
    # Normal lot intake must reject already-expired lots
    expired_intake = APIClient()
    expired_intake.force_authenticate(user=manager_b)
    assert (
        expired_intake.post(
            "/api/v1/inventory/lots/intake/",
            {
                "product": prod_b.id,
                "lot_number": "LOT-B-EXP-REJECT",
                "expiration_date": (timezone.localdate() - timedelta(days=1)).isoformat(),
                "quantity": 10,
            },
            format="json",
        ).status_code
        == 400
    )

    expired_lot_b = LotBatch.objects.create(
        store=store_b,
        product=prod_b,
        lot_number="LOT-B-EXP",
        expiration_date=timezone.localdate() - timedelta(days=1),
        received_at=timezone.now() - timedelta(days=10),
        initial_quantity=10,
        remaining_quantity=10,
        status=LotBatch.Status.EXPIRED,
        created_by=manager_b,
    )

    client_a = APIClient()
    client_a.force_authenticate(user=manager_a)

    # Cross-store adjust and lookup must be denied
    cross_adjust = client_a.post(
        f"/api/v1/inventory/lots/{lot_b.id}/adjust/",
        {
            "direction": "DECREASE",
            "movement_type": "ADJUSTMENT",
            "quantity": 1,
            "reason": "Cross",
        },
        format="json",
    )
    assert cross_adjust.status_code == 403

    cross_lookup = client_a.get(
        "/api/v1/catalog/products/lookup/",
        {"barcode": prod_b.barcode, "store_id": store_b.id},
    )
    assert cross_lookup.status_code == 403

    # Store B manager: FEFO stock-out cannot deduct zero, insufficient, or expired stock
    client_b = APIClient()
    client_b.force_authenticate(user=manager_b)

    zero_out = client_b.post(
        "/api/v1/inventory/fefo-out/",
        {"product": prod_b.id, "quantity": 0},
        format="json",
    )
    assert zero_out.status_code == 400

    # Only 5 active units exist (10 are expired), so requesting 6 must fail atomically
    insufficient_out = client_b.post(
        "/api/v1/inventory/fefo-out/",
        {"product": prod_b.id, "quantity": 6},
        format="json",
    )
    assert insufficient_out.status_code == 400

    lot_b.refresh_from_db()
    expired_lot_b.refresh_from_db()
    assert lot_b.remaining_quantity == 5
    assert expired_lot_b.remaining_quantity == 10
    assert LotBatch.objects.filter(store=store_b, product=prod_b).count() == 2
