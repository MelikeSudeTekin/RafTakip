"""Tests for Phase 05 lot/batch intake, status calculation, and stock movements."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.models import LotBatch, StockMovement
from apps.inventory.services import get_store_today
from apps.stores.models import Store


@pytest.fixture
def inventory_setup(db):
    """Create two stores, users across roles, categories, and products."""
    store_a = Store.objects.create(
        name="Market A",
        code="INV-A",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )
    store_b = Store.objects.create(
        name="Market B",
        code="INV-B",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
        is_active=True,
    )

    admin = User.objects.create_user(
        username="inv_admin",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="inv_manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a = User.objects.create_user(
        username="inv_staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    staff_b = User.objects.create_user(
        username="inv_staff_b",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_b,
    )

    cat_a = Category.objects.create(store=store_a, name="Süt Ürünleri")
    cat_b = Category.objects.create(store=store_b, name="Süt Ürünleri")

    milk_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        barcode="8690001112223",
        name="Tam Yağlı Süt 1L",
        unit="adet",
    )
    inactive_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        barcode="8690001119991",
        name="Pasif Ürün",
        is_active=False,
    )
    milk_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        barcode="8690001112223",
        name="Tam Yağlı Süt 1L",
        unit="adet",
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "milk_a": milk_a,
        "inactive_a": inactive_a,
        "milk_b": milk_b,
    }


def _auth_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_unauthenticated_lot_intake_and_list_rejected():
    client = APIClient()
    assert client.get(reverse("lot-list")).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.post(reverse("lot-intake"), data={}).status_code == status.HTTP_401_UNAUTHORIZED
    assert client.get(reverse("stock-movement-list")).status_code == status.HTTP_401_UNAUTHORIZED


@pytest.mark.django_db
def test_same_barcode_different_lots_and_skt_are_separate(inventory_setup):
    staff_a = inventory_setup["staff_a"]
    store_a = inventory_setup["store_a"]
    milk_a = inventory_setup["milk_a"]
    client = _auth_client(staff_a)

    today = get_store_today(store_a)
    intake_url = reverse("lot-intake")

    # 1. Intake first lot using formatted barcode
    resp1 = client.post(
        intake_url,
        data={
            "barcode": "8690-00111-2223",
            "lot_number": "LOT-2026-01",
            "expiration_date": (today + timedelta(days=20)).isoformat(),
            "quantity": 12,
            "reason": "Sabah sevkiyatı",
        },
        format="json",
    )
    assert resp1.status_code == status.HTTP_201_CREATED
    assert resp1.data["lot"]["product"] == milk_a.id
    assert resp1.data["lot"]["initial_quantity"] == 12
    assert resp1.data["lot"]["remaining_quantity"] == 12
    assert resp1.data["lot"]["status"] == LotBatch.Status.ACTIVE
    assert resp1.data["movement"]["movement_type"] == StockMovement.MovementType.INTAKE
    assert resp1.data["movement"]["quantity"] == 12
    assert resp1.data["movement"]["performed_by"] == staff_a.id

    # 2. Intake second lot with same barcode, different lot_number
    resp2 = client.post(
        intake_url,
        data={
            "barcode": "8690001112223",
            "lot_number": "LOT-2026-02",
            "expiration_date": (today + timedelta(days=5)).isoformat(),
            "quantity": 6,
        },
        format="json",
    )
    assert resp2.status_code == status.HTTP_201_CREATED
    assert resp2.data["lot"]["id"] != resp1.data["lot"]["id"]
    assert resp2.data["lot"]["status"] == LotBatch.Status.WARNING

    # 3. Intake third lot with same barcode and lot_number as #1, but different SKT
    resp3 = client.post(
        intake_url,
        data={
            "product": milk_a.id,
            "lot_number": "LOT-2026-01",
            "expiration_date": (today + timedelta(days=2)).isoformat(),
            "quantity": 4,
        },
        format="json",
    )
    assert resp3.status_code == status.HTTP_201_CREATED
    assert resp3.data["lot"]["status"] == LotBatch.Status.CRITICAL

    assert LotBatch.objects.filter(store=store_a, product=milk_a).count() == 3
    assert StockMovement.objects.filter(
        store=store_a,
        lot_batch__product=milk_a,
        movement_type=StockMovement.MovementType.INTAKE,
    ).count() == 3

    # List should be FEFO-ordered (closest expiration_date first)
    list_resp = client.get(reverse("lot-list"), {"barcode": "8690-00111-2223"})
    assert list_resp.status_code == status.HTTP_200_OK
    results = list_resp.data["results"]
    assert len(results) == 3
    assert [r["id"] for r in results] == [
        resp3.data["lot"]["id"],
        resp2.data["lot"]["id"],
        resp1.data["lot"]["id"],
    ]


@pytest.mark.django_db
def test_duplicate_store_product_lot_expiration_rejected(inventory_setup):
    client = _auth_client(inventory_setup["manager_a"])
    today = get_store_today(inventory_setup["store_a"])
    payload = {
        "product": inventory_setup["milk_a"].id,
        "lot_number": "LOT-DUP-1",
        "expiration_date": (today + timedelta(days=10)).isoformat(),
        "quantity": 5,
    }
    first = client.post(reverse("lot-intake"), data=payload, format="json")
    assert first.status_code == status.HTTP_201_CREATED

    second = client.post(reverse("lot-intake"), data=payload, format="json")
    assert second.status_code == status.HTTP_400_BAD_REQUEST
    assert "lot_number" in second.data


@pytest.mark.django_db
def test_lot_intake_validation_edges(inventory_setup):
    client = _auth_client(inventory_setup["staff_a"])
    store_a = inventory_setup["store_a"]
    milk_a = inventory_setup["milk_a"]
    today = get_store_today(store_a)
    url = reverse("lot-intake")

    # Past expiration date rejected
    past_resp = client.post(
        url,
        data={
            "product": milk_a.id,
            "lot_number": "LOT-PAST",
            "expiration_date": (today - timedelta(days=1)).isoformat(),
            "quantity": 3,
        },
        format="json",
    )
    assert past_resp.status_code == status.HTTP_400_BAD_REQUEST
    assert "expiration_date" in past_resp.data

    # Non-positive quantity rejected
    zero_qty = client.post(
        url,
        data={
            "product": milk_a.id,
            "lot_number": "LOT-ZERO",
            "expiration_date": (today + timedelta(days=10)).isoformat(),
            "quantity": 0,
        },
        format="json",
    )
    assert zero_qty.status_code == status.HTTP_400_BAD_REQUEST
    assert "quantity" in zero_qty.data

    # Inactive product rejected
    inactive_resp = client.post(
        url,
        data={
            "product": inventory_setup["inactive_a"].id,
            "lot_number": "LOT-INACT",
            "expiration_date": (today + timedelta(days=10)).isoformat(),
            "quantity": 2,
        },
        format="json",
    )
    assert inactive_resp.status_code == status.HTTP_400_BAD_REQUEST
    assert "product" in inactive_resp.data

    # Missing both product and barcode rejected
    missing_prod = client.post(
        url,
        data={
            "lot_number": "LOT-NOPROD",
            "expiration_date": (today + timedelta(days=10)).isoformat(),
            "quantity": 2,
        },
        format="json",
    )
    assert missing_prod.status_code == status.HTTP_400_BAD_REQUEST

    # Whitespace-only lot_number rejected
    blank_lot = client.post(
        url,
        data={
            "product": milk_a.id,
            "lot_number": "   ",
            "expiration_date": (today + timedelta(days=10)).isoformat(),
            "quantity": 2,
        },
        format="json",
    )
    assert blank_lot.status_code == status.HTTP_400_BAD_REQUEST


@pytest.mark.django_db
def test_store_isolation_and_admin_access(inventory_setup):
    staff_a = inventory_setup["staff_a"]
    staff_b = inventory_setup["staff_b"]
    admin = inventory_setup["admin"]
    store_a = inventory_setup["store_a"]
    store_b = inventory_setup["store_b"]
    milk_a = inventory_setup["milk_a"]
    milk_b = inventory_setup["milk_b"]
    today = get_store_today(store_a)

    client_a = _auth_client(staff_a)
    client_b = _auth_client(staff_b)
    admin_client = _auth_client(admin)

    # Staff A cannot intake for Store B product
    cross_intake = client_a.post(
        reverse("lot-intake"),
        data={
            "product": milk_b.id,
            "lot_number": "LOT-CROSS",
            "expiration_date": (today + timedelta(days=10)).isoformat(),
            "quantity": 5,
        },
        format="json",
    )
    assert cross_intake.status_code == status.HTTP_403_FORBIDDEN

    # Staff A intakes in Store A, Staff B intakes in Store B
    lot_a_resp = client_a.post(
        reverse("lot-intake"),
        data={
            "product": milk_a.id,
            "lot_number": "LOT-A1",
            "expiration_date": (today + timedelta(days=15)).isoformat(),
            "quantity": 10,
        },
        format="json",
    )
    assert lot_a_resp.status_code == status.HTTP_201_CREATED
    lot_a_id = lot_a_resp.data["lot"]["id"]

    lot_b_resp = client_b.post(
        reverse("lot-intake"),
        data={
            "product": milk_b.id,
            "lot_number": "LOT-B1",
            "expiration_date": (today + timedelta(days=15)).isoformat(),
            "quantity": 8,
        },
        format="json",
    )
    assert lot_b_resp.status_code == status.HTTP_201_CREATED

    # Staff A cannot retrieve Store B's lot detail or see it in list/movements
    assert (
        client_a.get(reverse("lot-detail", kwargs={"pk": lot_b_resp.data["lot"]["id"]})).status_code
        == status.HTTP_403_FORBIDDEN
    )
    list_a = client_a.get(reverse("lot-list"))
    assert [item["id"] for item in list_a.data["results"]] == [lot_a_id]

    mov_a = client_a.get(reverse("stock-movement-list"))
    assert len(mov_a.data["results"]) == 1
    assert mov_a.data["results"][0]["lot_batch"] == lot_a_id

    # Admin can filter by store_id
    admin_list_b = admin_client.get(reverse("lot-list"), {"store_id": store_b.id})
    assert admin_list_b.status_code == status.HTTP_200_OK
    assert len(admin_list_b.data["results"]) == 1
    assert admin_list_b.data["results"][0]["lot_number"] == "LOT-B1"

    # Admin intake with explicit store + barcode
    admin_intake = admin_client.post(
        reverse("lot-intake"),
        data={
            "store": store_a.id,
            "barcode": milk_a.barcode,
            "lot_number": "LOT-ADM-1",
            "expiration_date": (today + timedelta(days=12)).isoformat(),
            "quantity": 7,
        },
        format="json",
    )
    assert admin_intake.status_code == status.HTTP_201_CREATED
    assert admin_intake.data["lot"]["store"] == store_a.id
    assert timezone.is_aware(LotBatch.objects.get(pk=admin_intake.data["lot"]["id"]).received_at)
