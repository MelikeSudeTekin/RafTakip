"""Tests for immutable audit trail recording and read-only query API."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import record_audit_log
from apps.catalog.models import Category, Product
from apps.stores.models import Store


@pytest.fixture
def audit_setup(db):
    store_a = Store.objects.create(name="Store A", code="STA", timezone="Europe/Istanbul")
    store_b = Store.objects.create(name="Store B", code="STB", timezone="Europe/Istanbul")

    admin_user = User.objects.create_user(
        username="admin_audit",
        password="StrongPassword123!",
        role=User.Role.ADMIN,
    )
    manager_a = User.objects.create_user(
        username="manager_a",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a = User.objects.create_user(
        username="staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    manager_b = User.objects.create_user(
        username="manager_b",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_b,
    )

    category_a = Category.objects.create(store=store_a, name="Dairy")
    product_a = Product.objects.create(
        store=store_a,
        category=category_a,
        barcode="8690000001001",
        name="Milk 1L",
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "admin": admin_user,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "manager_b": manager_b,
        "category_a": category_a,
        "product_a": product_a,
    }


def _auth_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


@pytest.mark.django_db
def test_inventory_operations_create_audit_logs(audit_setup):
    """Lot intake, FEFO stock out, and stock adjustment/waste create audit logs."""
    staff = audit_setup["staff_a"]
    manager = audit_setup["manager_a"]
    product = audit_setup["product_a"]
    tomorrow = (timezone.localdate() + timedelta(days=10)).isoformat()

    staff_client = _auth_client(staff)
    intake_resp = staff_client.post(
        "/api/v1/inventory/lots/intake/",
        {
            "product": product.id,
            "lot_number": "LOT-AUD-01",
            "expiration_date": tomorrow,
            "quantity": 10,
            "reason": "Sabah sevkiyat",
        },
        format="json",
    )
    assert intake_resp.status_code == 201
    lot_id = intake_resp.data["lot"]["id"]

    intake_log = AuditLog.objects.get(action="LOT_INTAKE", entity_id=str(lot_id))
    assert intake_log.actor_id == staff.id
    assert intake_log.store_id == product.store_id
    assert intake_log.metadata["lot_number"] == "LOT-AUD-01"
    assert intake_log.metadata["quantity"] == 10

    fefo_resp = staff_client.post(
        "/api/v1/inventory/fefo-out/",
        {"barcode": product.barcode, "quantity": 4, "reason": "Kasa satışı"},
        format="json",
    )
    assert fefo_resp.status_code == 200

    fefo_log = AuditLog.objects.get(action="FEFO_STOCK_OUT", entity_id=str(product.id))
    assert fefo_log.actor_id == staff.id
    assert fefo_log.metadata["total_quantity"] == 4
    assert len(fefo_log.metadata["affected_lots"]) == 1
    assert fefo_log.metadata["affected_lots"][0]["deducted"] == 4

    manager_client = _auth_client(manager)
    waste_resp = manager_client.post(
        f"/api/v1/inventory/lots/{lot_id}/adjust/",
        {
            "direction": "DECREASE",
            "quantity": 2,
            "movement_type": "WASTE",
            "reason": "Hasarlı ambalaj",
        },
        format="json",
    )
    assert waste_resp.status_code == 200

    waste_log = AuditLog.objects.get(action="STOCK_WASTE", entity_id=str(lot_id))
    assert waste_log.actor_id == manager.id
    assert waste_log.metadata["previous_remaining"] == 6
    assert waste_log.metadata["new_remaining"] == 4
    assert waste_log.metadata["reason"] == "Hasarlı ambalaj"


@pytest.mark.django_db
def test_catalog_and_user_operations_create_sanitized_audit_logs(audit_setup):
    """Catalog and user mutations record audit logs without sensitive PII/passwords."""
    manager = audit_setup["manager_a"]
    admin_user = audit_setup["admin"]
    store_a = audit_setup["store_a"]

    manager_client = _auth_client(manager)
    cat_resp = manager_client.post(
        "/api/v1/catalog/categories/",
        {"name": "Bakery"},
        format="json",
    )
    assert cat_resp.status_code == 201
    cat_id = cat_resp.data["id"]
    assert AuditLog.objects.filter(
        action="CATEGORY_CREATED", entity_type="Category", entity_id=str(cat_id)
    ).exists()

    prod_resp = manager_client.post(
        "/api/v1/catalog/products/",
        {
            "category": cat_id,
            "barcode": "8690000002002",
            "name": "Sourdough Bread",
        },
        format="json",
    )
    assert prod_resp.status_code == 201
    prod_id = prod_resp.data["id"]

    patch_resp = manager_client.patch(
        f"/api/v1/catalog/products/{prod_id}/",
        {"name": "Artisan Sourdough"},
        format="json",
    )
    assert patch_resp.status_code == 200
    update_log = AuditLog.objects.get(
        action="PRODUCT_UPDATED", entity_type="Product", entity_id=str(prod_id)
    )
    assert "name" in update_log.metadata["changed_fields"]

    del_resp = manager_client.delete(f"/api/v1/catalog/products/{prod_id}/")
    assert del_resp.status_code == 204
    assert AuditLog.objects.filter(
        action="PRODUCT_DEACTIVATED", entity_type="Product", entity_id=str(prod_id)
    ).exists()

    admin_client = _auth_client(admin_user)
    user_resp = admin_client.post(
        "/api/v1/accounts/users/",
        {
            "username": "new_staff_audit",
            "password": "StrongPassword123!",
            "role": User.Role.STAFF,
            "store": store_a.id,
            "email": "staff@example.com",
            "first_name": "Ada",
            "last_name": "Lovelace",
        },
        format="json",
    )
    assert user_resp.status_code == 201
    new_user_id = user_resp.data["id"]

    user_log = AuditLog.objects.get(
        action="USER_CREATED", entity_type="User", entity_id=str(new_user_id)
    )
    assert user_log.actor_id == admin_user.id
    assert user_log.metadata["username"] == "new_staff_audit"
    assert "password" not in user_log.metadata
    assert "email" not in user_log.metadata
    assert "first_name" not in user_log.metadata


@pytest.mark.django_db
def test_audit_api_permissions_and_store_isolation(audit_setup):
    """Only MANAGER (own store) and ADMIN (all stores) can query audit logs."""
    store_a = audit_setup["store_a"]
    store_b = audit_setup["store_b"]
    log_a = record_audit_log(
        store=store_a,
        actor=audit_setup["manager_a"],
        action="LOT_INTAKE",
        entity_type="LotBatch",
        entity_id=101,
    )
    log_b = record_audit_log(
        store=store_b,
        actor=audit_setup["manager_b"],
        action="LOT_INTAKE",
        entity_type="LotBatch",
        entity_id=202,
    )

    anon_client = APIClient()
    assert anon_client.get("/api/v1/audit/logs/").status_code == 401

    staff_client = _auth_client(audit_setup["staff_a"])
    assert staff_client.get("/api/v1/audit/logs/").status_code == 403
    assert staff_client.get(f"/api/v1/audit/logs/{log_a.id}/").status_code == 403

    manager_a_client = _auth_client(audit_setup["manager_a"])
    list_resp = manager_a_client.get("/api/v1/audit/logs/")
    assert list_resp.status_code == 200
    returned_ids = {item["id"] for item in list_resp.data["results"]}
    assert log_a.id in returned_ids
    assert log_b.id not in returned_ids

    assert manager_a_client.get(f"/api/v1/audit/logs/{log_a.id}/").status_code == 200
    assert manager_a_client.get(f"/api/v1/audit/logs/{log_b.id}/").status_code == 403
    assert (
        manager_a_client.get(f"/api/v1/audit/logs/?store_id={store_b.id}").status_code
        == 403
    )

    admin_client = _auth_client(audit_setup["admin"])
    admin_resp = admin_client.get("/api/v1/audit/logs/")
    assert admin_resp.status_code == 200
    admin_ids = {item["id"] for item in admin_resp.data["results"]}
    assert {log_a.id, log_b.id}.issubset(admin_ids)

    filtered_resp = admin_client.get(f"/api/v1/audit/logs/?store_id={store_b.id}")
    assert filtered_resp.status_code == 200
    assert [item["id"] for item in filtered_resp.data["results"]] == [log_b.id]


@pytest.mark.django_db
def test_audit_api_is_immutable(audit_setup):
    """Audit endpoints reject POST, PUT, PATCH, and DELETE requests."""
    log = record_audit_log(
        store=audit_setup["store_a"],
        actor=audit_setup["manager_a"],
        action="LOT_INTAKE",
        entity_type="LotBatch",
        entity_id=1,
    )
    admin_client = _auth_client(audit_setup["admin"])

    assert admin_client.post("/api/v1/audit/logs/", {}, format="json").status_code == 405
    assert (
        admin_client.put(f"/api/v1/audit/logs/{log.id}/", {}, format="json").status_code
        == 405
    )
    assert (
        admin_client.patch(
            f"/api/v1/audit/logs/{log.id}/", {"action": "TAMPERED"}, format="json"
        ).status_code
        == 405
    )
    assert admin_client.delete(f"/api/v1/audit/logs/{log.id}/").status_code == 405


@pytest.mark.django_db
def test_audit_api_filters_and_query_count(audit_setup, django_assert_num_queries):
    """Audit log list supports filtering and avoids N+1 queries."""
    store_a = audit_setup["store_a"]
    manager_a = audit_setup["manager_a"]
    today_str = timezone.localdate().isoformat()

    for idx in range(5):
        record_audit_log(
            store=store_a,
            actor=manager_a,
            action="LOT_INTAKE" if idx % 2 == 0 else "FEFO_STOCK_OUT",
            entity_type="LotBatch",
            entity_id=100 + idx,
            metadata={"seq": idx},
        )

    manager_client = _auth_client(manager_a)
    # 1 count query + 1 select_related list query (+ optional store/user checks)
    with django_assert_num_queries(2):
        resp = manager_client.get(
            f"/api/v1/audit/logs/?action=LOT_INTAKE&entity_type=LotBatch&date_from={today_str}&date_to={today_str}"
        )
    assert resp.status_code == 200
    assert resp.data["count"] == 3
    assert all(item["action"] == "LOT_INTAKE" for item in resp.data["results"])

    invalid_date_resp = manager_client.get("/api/v1/audit/logs/?date_from=not-a-date")
    assert invalid_date_resp.status_code == 400
