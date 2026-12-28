"""Tests for RafTakip Django Templates + HTMX web dashboard."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.expiry_service import scan_store_expiry_alerts
from apps.inventory.models import ExpiryAlert, LotBatch
from apps.stores.models import Store
from apps.tasks.models import StaffTask

pytestmark = pytest.mark.django_db


@pytest.fixture
def web_data():
    """Create two isolated stores with users, categories, products, and lots."""
    store_a = Store.objects.create(
        name="Merkez Market",
        code="MRK01",
        warning_days=7,
        critical_days=3,
    )
    store_b = Store.objects.create(
        name="Şube Market",
        code="SUB02",
        warning_days=7,
        critical_days=3,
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
    staff_a2 = User.objects.create_user(
        username="staff_a2",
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

    cat_a = Category.objects.create(store=store_a, name="Süt Ürünleri")
    cat_b = Category.objects.create(store=store_b, name="Atıştırmalık")

    prod_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        barcode="869000100001",
        name="Tam Yağlı Süt 1L",
        unit="adet",
    )
    prod_b = Product.objects.create(
        store=store_b,
        category=cat_b,
        barcode="869000200001",
        name="=FORMUL_URUN",
        unit="adet",
    )

    today = timezone.localdate()
    lot_critical = LotBatch.objects.create(
        store=store_a,
        product=prod_a,
        lot_number="LOT-CRIT-1",
        expiration_date=today + timedelta(days=2),
        initial_quantity=10,
        remaining_quantity=10,
        status=LotBatch.Status.CRITICAL,
        created_by=manager_a,
    )
    lot_safe = LotBatch.objects.create(
        store=store_a,
        product=prod_a,
        lot_number="LOT-SAFE-2",
        expiration_date=today + timedelta(days=20),
        initial_quantity=15,
        remaining_quantity=15,
        status=LotBatch.Status.ACTIVE,
        created_by=manager_a,
    )
    lot_b = LotBatch.objects.create(
        store=store_b,
        product=prod_b,
        lot_number="LOT-B-1",
        expiration_date=today + timedelta(days=1),
        initial_quantity=5,
        remaining_quantity=5,
        status=LotBatch.Status.CRITICAL,
        created_by=manager_b,
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_a2": staff_a2,
        "manager_b": manager_b,
        "prod_a": prod_a,
        "prod_b": prod_b,
        "lot_critical": lot_critical,
        "lot_safe": lot_safe,
        "lot_b": lot_b,
        "today": today,
    }


def test_unauthenticated_redirects_to_login(client):
    for url_name in ("web:dashboard", "web:tasks", "web:inventory", "web:expiry_waste_csv"):
        resp = client.get(reverse(url_name))
        assert resp.status_code == 302
        assert "/login/" in resp.url


def test_login_and_role_redirects(client, web_data):
    resp = client.post(
        reverse("web:login"),
        {"username": "manager_a", "password": "StrongPassword123!"},
    )
    assert resp.status_code == 302
    assert resp.url == reverse("web:dashboard")

    client.post(reverse("web:logout"))

    resp = client.post(
        reverse("web:login"),
        {"username": "staff_a", "password": "StrongPassword123!"},
    )
    assert resp.status_code == 302
    assert resp.url == reverse("web:tasks")


def test_staff_cannot_access_manager_web_routes(client, web_data):
    client.force_login(web_data["staff_a"])
    assert client.get(reverse("web:dashboard")).status_code == 403
    assert client.get(reverse("web:inventory")).status_code == 403
    assert client.get(reverse("web:expiry_waste_csv")).status_code == 403
    assert client.post(reverse("web:alert_scan")).status_code == 403
    assert client.post(reverse("web:tasks"), {}).status_code == 403


def test_dashboard_kpis_accessibility_and_store_isolation(client, web_data):
    client.force_login(web_data["manager_a"])
    resp = client.get(reverse("web:dashboard"))
    assert resp.status_code == 200
    html = resp.content.decode("utf-8")

    assert 'lang="tr"' in html
    assert 'href="#main-content"' in html
    assert '<main id="main-content"' in html
    assert "Yönetici Paneli" in html
    # Store A critical count=1, active stock=25; Store B product must not leak
    assert "=FORMUL_URUN" not in html
    assert "LOT-B-1" not in html


def test_htmx_alert_scan_and_acknowledge(client, web_data):
    client.force_login(web_data["manager_a"])

    scan_resp = client.post(
        reverse("web:alert_scan"),
        HTTP_HX_REQUEST="true",
    )
    assert scan_resp.status_code == 200
    scan_html = scan_resp.content.decode("utf-8")
    assert "LOT-CRIT-1" in scan_html
    assert "Tam Yağlı Süt 1L" in scan_html

    alert = ExpiryAlert.objects.get(store=web_data["store_a"], lot_batch=web_data["lot_critical"])
    ack_resp = client.post(
        reverse("web:alert_ack", args=[alert.id]),
        HTTP_HX_REQUEST="true",
    )
    assert ack_resp.status_code == 200
    alert.refresh_from_db()
    assert alert.is_acknowledged is True

    # Cross-store alert acknowledge must fail
    scan_store_expiry_alerts(web_data["store_b"], actor=web_data["manager_b"])
    alert_b = ExpiryAlert.objects.get(store=web_data["store_b"])
    cross_resp = client.post(reverse("web:alert_ack", args=[alert_b.id]))
    assert cross_resp.status_code == 302
    alert_b.refresh_from_db()
    assert alert_b.is_acknowledged is False


def test_task_creation_and_staff_transition(client, web_data):
    client.force_login(web_data["manager_a"])
    create_resp = client.post(
        reverse("web:tasks"),
        {
            "lot_batch": web_data["lot_critical"].id,
            "task_type": StaffTask.TaskType.PULL_FORWARD,
            "assigned_to": web_data["staff_a"].id,
            "note": "Ön sıraya al",
        },
    )
    assert create_resp.status_code == 302
    task = StaffTask.objects.get(store=web_data["store_a"], assigned_to=web_data["staff_a"])
    assert task.status == StaffTask.Status.PENDING

    # Another staff member cannot transition staff_a's task
    client.force_login(web_data["staff_a2"])
    client.post(
        reverse("web:task_transition", args=[task.id]),
        {"new_status": StaffTask.Status.IN_PROGRESS},
    )
    task.refresh_from_db()
    assert task.status == StaffTask.Status.PENDING

    # Assigned staff transitions task via HTMX
    client.force_login(web_data["staff_a"])
    tr_resp = client.post(
        reverse("web:task_transition", args=[task.id]),
        {"new_status": StaffTask.Status.COMPLETED},
        HTTP_HX_REQUEST="true",
    )
    assert tr_resp.status_code == 200
    task.refresh_from_db()
    assert task.status == StaffTask.Status.COMPLETED


def test_inventory_intake_fefo_adjust_and_csv_export(client, web_data):
    client.force_login(web_data["manager_a"])

    # 1. Lot intake
    intake_resp = client.post(
        reverse("web:inventory"),
        {
            "action": "intake",
            "barcode": "869000100001",
            "lot_number": "LOT-NEW-3",
            "expiration_date": (web_data["today"] + timedelta(days=30)).isoformat(),
            "quantity": 8,
            "reason": "Yeni sevkiyat",
        },
    )
    assert intake_resp.status_code == 302
    assert LotBatch.objects.filter(lot_number="LOT-NEW-3").exists()

    # 2. FEFO stock out deducts from earliest expiring lot (LOT-CRIT-1) first
    fefo_resp = client.post(
        reverse("web:inventory"),
        {
            "action": "fefo_out",
            "barcode": "869000100001",
            "quantity": 4,
            "reason": "Kasa çıkışı",
        },
    )
    assert fefo_resp.status_code == 302
    web_data["lot_critical"].refresh_from_db()
    assert web_data["lot_critical"].remaining_quantity == 6

    # 3. Stock adjustment
    adj_resp = client.post(
        reverse("web:inventory"),
        {
            "action": "adjust",
            "lot_batch": web_data["lot_critical"].id,
            "direction": "DECREASE",
            "movement_type": "WASTE",
            "quantity": 1,
            "reason": "Hasarlı ambalaj",
        },
    )
    assert adj_resp.status_code == 302
    web_data["lot_critical"].refresh_from_db()
    assert web_data["lot_critical"].remaining_quantity == 5

    # 4. CSV export is store-scoped and uses GG.AA.YYYY format
    csv_resp = client.get(reverse("web:expiry_waste_csv"))
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp["Content-Type"]
    csv_text = csv_resp.content.decode("utf-8-sig")
    assert "Tam Yağlı Süt 1L" in csv_text
    assert "LOT-CRIT-1" in csv_text
    assert web_data["lot_critical"].expiration_date.strftime("%d.%m.%Y") in csv_text
    assert "LOT-B-1" not in csv_text
