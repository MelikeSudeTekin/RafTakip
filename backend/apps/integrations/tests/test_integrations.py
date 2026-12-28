"""Tests for Phase 15 OCR prototype (human-in-the-loop) and POS sandbox contract."""

from __future__ import annotations

import hashlib
import hmac
from datetime import UTC, date, datetime, timedelta

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.catalog.models import Category, Product
from apps.integrations.models import OCRScanDraft, POSSyncRecord
from apps.integrations.ocr_adapter import HeuristicOCRPrototypeAdapter
from apps.integrations.pos_adapter import SandboxPOSAdapter
from apps.inventory.models import LotBatch, StockMovement
from apps.inventory.services import intake_lot
from apps.stores.models import Store


@pytest.fixture
def integration_setup(db):
    store_a = Store.objects.create(name="Merkez Market", code="STR-INT-A")
    store_b = Store.objects.create(name="Şube Market", code="STR-INT-B")

    manager_a = User.objects.create_user(
        username="int_mgr_a",
        email="mgr_a@example.com",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store_a,
    )
    staff_a = User.objects.create_user(
        username="int_staff_a",
        email="staff_a@example.com",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_a,
    )
    staff_b = User.objects.create_user(
        username="int_staff_b",
        email="staff_b@example.com",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store_b,
    )

    cat_a = Category.objects.create(store=store_a, name="Süt Ürünleri")
    prod_a = Product.objects.create(
        store=store_a,
        category=cat_a,
        name="Tam Yağlı Süt 1L",
        barcode="8690504000101",
    )
    prod_a2 = Product.objects.create(
        store=store_a,
        category=cat_a,
        name="Yoğurt 500g",
        barcode="8690504000202",
    )

    return {
        "store_a": store_a,
        "store_b": store_b,
        "manager_a": manager_a,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "prod_a": prod_a,
        "prod_a2": prod_a2,
    }


def test_heuristic_ocr_adapter_extracts_candidates_as_prototype():
    adapter = HeuristicOCRPrototypeAdapter()
    result = adapter.extract_candidates(
        raw_text="Urun: 8690504000101 LOT: AB-2026 SKT: 25.12.2026",
        image_name="sut_etiket.jpg",
    )
    assert result.is_prototype is True
    assert result.requires_human_verification is True
    assert result.extracted_barcode == "8690504000101"
    assert result.extracted_lot_number == "AB-2026"
    assert result.extracted_expiration_date == date(2026, 12, 25)
    assert result.confidence_score == 1.0


def test_ocr_draft_requires_human_confirmation_before_lot_intake(integration_setup):
    client = APIClient()
    client.force_authenticate(user=integration_setup["staff_a"])
    prod = integration_setup["prod_a"]

    # Step 1: Create prototype OCR draft -> MUST NOT create LotBatch automatically
    create_resp = client.post(
        "/api/v1/integrations/ocr/drafts/",
        {
            "raw_text": f"Barkod {prod.barcode} LOT: OCR-L1 SKT: 2027-01-15",
            "image_name": "label.png",
        },
        format="json",
    )
    assert create_resp.status_code == 201
    data = create_resp.json()
    assert data["status"] == OCRScanDraft.Status.PENDING_VERIFICATION
    assert data["is_prototype"] is True
    assert data["requires_human_verification"] is True
    assert data["extracted_barcode"] == prod.barcode
    assert data["extracted_lot_number"] == "OCR-L1"
    assert LotBatch.objects.count() == 0

    # Step 2: Confirm with human-verified fields -> creates LotBatch + AuditLog
    draft_id = data["id"]
    confirm_resp = client.post(
        f"/api/v1/integrations/ocr/drafts/{draft_id}/confirm/",
        {
            "barcode": prod.barcode,
            "lot_number": "OCR-L1-VERIFIED",
            "expiration_date": "2027-01-15",
            "quantity": 12,
        },
        format="json",
    )
    assert confirm_resp.status_code == 200
    confirmed = confirm_resp.json()
    assert confirmed["status"] == OCRScanDraft.Status.CONFIRMED
    assert confirmed["requires_human_verification"] is False
    assert confirmed["confirmed_lot_batch"] is not None

    lot = LotBatch.objects.get(pk=confirmed["confirmed_lot_batch"])
    assert lot.lot_number == "OCR-L1-VERIFIED"
    assert lot.remaining_quantity == 12
    assert AuditLog.objects.filter(action="OCR_DRAFT_CONFIRMED", entity_id=str(draft_id)).exists()

    # Step 3: Double confirmation is rejected
    retry_resp = client.post(
        f"/api/v1/integrations/ocr/drafts/{draft_id}/confirm/",
        {
            "barcode": prod.barcode,
            "lot_number": "OCR-L1-VERIFIED",
            "expiration_date": "2027-01-15",
            "quantity": 5,
        },
        format="json",
    )
    assert retry_resp.status_code == 400
    assert LotBatch.objects.count() == 1


def test_ocr_draft_reject_and_store_isolation(integration_setup):
    client = APIClient()
    client.force_authenticate(user=integration_setup["staff_a"])

    create_resp = client.post(
        "/api/v1/integrations/ocr/drafts/",
        {"raw_text": "Okunamayan etiket"},
        format="json",
    )
    assert create_resp.status_code == 201
    draft_id = create_resp.json()["id"]

    # Staff from store B cannot confirm or reject store A's draft
    client_b = APIClient()
    client_b.force_authenticate(user=integration_setup["staff_b"])
    forbidden_resp = client_b.post(
        f"/api/v1/integrations/ocr/drafts/{draft_id}/reject/",
        {"rejection_reason": "Yetkisiz"},
        format="json",
    )
    assert forbidden_resp.status_code == 403

    # Store A staff rejects -> no LotBatch created
    reject_resp = client.post(
        f"/api/v1/integrations/ocr/drafts/{draft_id}/reject/",
        {"rejection_reason": "Etiket silik"},
        format="json",
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == OCRScanDraft.Status.REJECTED
    assert LotBatch.objects.count() == 0
    assert AuditLog.objects.filter(action="OCR_DRAFT_REJECTED", entity_id=str(draft_id)).exists()


def test_pos_sandbox_sale_fefo_idempotency_and_rollback(integration_setup):
    store_a = integration_setup["store_a"]
    manager_a = integration_setup["manager_a"]
    staff_a = integration_setup["staff_a"]
    prod_a = integration_setup["prod_a"]
    prod_a2 = integration_setup["prod_a2"]

    today = date.today()
    lot_earlier, _ = intake_lot(
        actor=manager_a,
        product=prod_a,
        lot_number="LOT-EARLY",
        expiration_date=today + timedelta(days=5),
        quantity=4,
    )
    lot_later, _ = intake_lot(
        actor=manager_a,
        product=prod_a,
        lot_number="LOT-LATE",
        expiration_date=today + timedelta(days=20),
        quantity=10,
    )
    intake_lot(
        actor=manager_a,
        product=prod_a2,
        lot_number="LOT-YOGURT",
        expiration_date=today + timedelta(days=10),
        quantity=2,
    )

    # STAFF is forbidden from POS sandbox endpoint
    staff_client = APIClient()
    staff_client.force_authenticate(user=staff_a)
    staff_resp = staff_client.post(
        "/api/v1/integrations/pos/sandbox/sale/",
        {
            "external_transaction_id": "TX-STAFF-1",
            "occurred_at": datetime.now(UTC).isoformat(),
            "lines": [{"barcode": prod_a.barcode, "quantity": 1}],
        },
        format="json",
    )
    assert staff_resp.status_code == 403

    # Manager sends atomic multi-line sandbox sale where line 2 exceeds stock -> full rollback
    mgr_client = APIClient()
    mgr_client.force_authenticate(user=manager_a)
    fail_resp = mgr_client.post(
        "/api/v1/integrations/pos/sandbox/sale/",
        {
            "external_transaction_id": "TX-ROLLBACK-1",
            "occurred_at": datetime.now(UTC).isoformat(),
            "lines": [
                {"barcode": prod_a.barcode, "quantity": 3},
                {"barcode": prod_a2.barcode, "quantity": 99},
            ],
        },
        format="json",
    )
    assert fail_resp.status_code == 400
    lot_earlier.refresh_from_db()
    assert lot_earlier.remaining_quantity == 4
    assert POSSyncRecord.objects.count() == 0

    # Valid FEFO sandbox sale consuming all of lot_earlier (4) + 2 from lot_later
    payload = {
        "external_transaction_id": "TX-SANDBOX-1001",
        "occurred_at": datetime.now(UTC).isoformat(),
        "lines": [{"barcode": prod_a.barcode, "quantity": 6}],
    }
    ok_resp = mgr_client.post("/api/v1/integrations/pos/sandbox/sale/", payload, format="json")
    assert ok_resp.status_code == 201
    record_data = ok_resp.json()
    assert record_data["is_sandbox"] is True
    assert record_data["status"] == POSSyncRecord.Status.SANDBOX_PROCESSED

    lot_earlier.refresh_from_db()
    lot_later.refresh_from_db()
    assert lot_earlier.remaining_quantity == 0
    assert lot_later.remaining_quantity == 8

    # Idempotent replay returns 200 and does NOT deduct stock again
    replay_resp = mgr_client.post("/api/v1/integrations/pos/sandbox/sale/", payload, format="json")
    assert replay_resp.status_code == 200
    lot_later.refresh_from_db()
    assert lot_later.remaining_quantity == 8
    assert StockMovement.objects.filter(
        store=store_a, movement_type=StockMovement.MovementType.FEFO_OUT
    ).count() == 2


def test_sandbox_pos_adapter_hmac_verification():
    adapter = SandboxPOSAdapter(shared_secret="test-secret")
    body = b'{"external_transaction_id":"TX-1"}'
    valid_sig = hmac.new(b"test-secret", body, hashlib.sha256).hexdigest()

    assert adapter.verify_signature(payload_bytes=body, signature=valid_sig) is True
    assert adapter.verify_signature(payload_bytes=body, signature="bad-sig") is False
    assert adapter.verify_signature(payload_bytes=body, signature="") is False
