"""Tests for Phase 14 notifications, preferences, FCM adapter, and delivery tracking."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product
from apps.inventory.expiry_service import scan_store_expiry_alerts
from apps.inventory.models import LotBatch
from apps.notifications.fcm_adapter import FCMDeliveryResult, FCMMessage
from apps.notifications.models import (
    DeviceToken,
    Notification,
    NotificationDelivery,
    NotificationPreference,
)
from apps.notifications.services import dispatch_notification, register_device_token
from apps.stores.models import Store
from apps.tasks.models import StaffTask
from apps.tasks.services import create_staff_task


class _SuccessFCMAdapter:
    """Fake FCM adapter that succeeds and records sent messages."""

    def __init__(self) -> None:
        self.sent_messages: list[FCMMessage] = []

    def send(self, message: FCMMessage) -> FCMDeliveryResult:
        self.sent_messages.append(message)
        return FCMDeliveryResult(success=True, provider_message_id="fcm-msg-123")


class _UnregisteredFCMAdapter:
    """Fake FCM adapter simulating an unregistered device token."""

    def send(self, message: FCMMessage) -> FCMDeliveryResult:
        return FCMDeliveryResult(
            success=False,
            error_message="FCM hatası: NotRegistered",
            deactivate_token=True,
        )


@pytest.fixture
def notif_setup(db):
    """Create store, users, category, product, and lot for notification tests."""
    store = Store.objects.create(
        name="Notif Market",
        code="NOTIF-01",
        timezone="Europe/Istanbul",
        warning_days=7,
        critical_days=3,
    )
    manager = User.objects.create_user(
        username="notif_manager",
        password="StrongPassword123!",
        role=User.Role.MANAGER,
        store=store,
    )
    staff_a = User.objects.create_user(
        username="notif_staff_a",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store,
    )
    staff_b = User.objects.create_user(
        username="notif_staff_b",
        password="StrongPassword123!",
        role=User.Role.STAFF,
        store=store,
    )
    category = Category.objects.create(store=store, name="Süt Ürünleri")
    product = Product.objects.create(
        store=store,
        category=category,
        barcode="8690000000141",
        name="Süt 1L",
    )
    lot = LotBatch.objects.create(
        store=store,
        product=product,
        lot_number="LOT-N14",
        expiration_date=date(2026, 12, 24),
        initial_quantity=10,
        remaining_quantity=10,
    )
    return {
        "store": store,
        "manager": manager,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "product": product,
        "lot": lot,
    }


def _auth_client(user: User) -> APIClient:
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_dispatch_notification_is_idempotent(notif_setup):
    """Duplicate idempotency_key must not create duplicate notifications or deliveries."""
    staff_a = notif_setup["staff_a"]
    store = notif_setup["store"]
    register_device_token(user=staff_a, token="fcm-token-a1", platform=DeviceToken.Platform.ANDROID)
    adapter = _SuccessFCMAdapter()

    notif1, created1 = dispatch_notification(
        recipient=staff_a,
        store=store,
        category=Notification.Category.TASK_ASSIGNED,
        title="Görev",
        body="Raf kontrolü yap",
        idempotency_key="task_assigned:999",
        fcm_adapter=adapter,
    )
    notif2, created2 = dispatch_notification(
        recipient=staff_a,
        store=store,
        category=Notification.Category.TASK_ASSIGNED,
        title="Görev",
        body="Raf kontrolü yap",
        idempotency_key="task_assigned:999",
        fcm_adapter=adapter,
    )

    assert created1 is True
    assert created2 is False
    assert notif1 is not None and notif2 is not None
    assert notif1.id == notif2.id
    assert Notification.objects.filter(recipient=staff_a).count() == 1
    assert len(adapter.sent_messages) == 1
    assert notif1.deliveries.filter(channel=NotificationDelivery.Channel.IN_APP).count() == 1
    assert notif1.deliveries.filter(channel=NotificationDelivery.Channel.FCM).count() == 1


def test_user_preferences_control_category_and_channels(notif_setup):
    """Category and channel preferences suppress or skip deliveries as configured."""
    staff_a = notif_setup["staff_a"]
    store = notif_setup["store"]
    register_device_token(user=staff_a, token="fcm-token-pref", platform=DeviceToken.Platform.IOS)
    adapter = _SuccessFCMAdapter()

    # 1. Disable expiry alerts -> notification is suppressed completely
    NotificationPreference.objects.create(
        user=staff_a,
        in_app_enabled=True,
        push_enabled=True,
        expiry_alerts_enabled=False,
        task_alerts_enabled=True,
    )
    suppressed, created = dispatch_notification(
        recipient=staff_a,
        store=store,
        category=Notification.Category.EXPIRY_ALERT,
        title="SKT Uyarısı",
        body="3 gün kaldı",
        idempotency_key="exp:1",
        fcm_adapter=adapter,
    )
    assert suppressed is None
    assert created is False

    # 2. Disable push_enabled, keep in_app_enabled -> IN_APP SENT, FCM SKIPPED
    pref = staff_a.notification_preference
    pref.push_enabled = False
    pref.save(update_fields=["push_enabled", "updated_at"])

    notif, created = dispatch_notification(
        recipient=staff_a,
        store=store,
        category=Notification.Category.TASK_ASSIGNED,
        title="Görev",
        body="Kontrol",
        idempotency_key="task:pref:1",
        fcm_adapter=adapter,
    )
    assert created is True
    assert notif is not None
    assert len(adapter.sent_messages) == 0
    in_app = notif.deliveries.get(channel=NotificationDelivery.Channel.IN_APP)
    fcm = notif.deliveries.get(channel=NotificationDelivery.Channel.FCM)
    assert in_app.status == NotificationDelivery.Status.SENT
    assert fcm.status == NotificationDelivery.Status.SKIPPED


def test_fcm_unregistered_token_is_deactivated(notif_setup):
    """FCM NotRegistered failure marks delivery FAILED and deactivates DeviceToken."""
    staff_a = notif_setup["staff_a"]
    device = register_device_token(
        user=staff_a,
        token="stale-fcm-token",
        platform=DeviceToken.Platform.ANDROID,
    )
    notif, created = dispatch_notification(
        recipient=staff_a,
        store=notif_setup["store"],
        category=Notification.Category.SYSTEM,
        title="Sistem",
        body="Test",
        idempotency_key="sys:stale-token",
        fcm_adapter=_UnregisteredFCMAdapter(),
    )
    assert created is True
    assert notif is not None
    fcm_delivery = notif.deliveries.get(channel=NotificationDelivery.Channel.FCM)
    assert fcm_delivery.status == NotificationDelivery.Status.FAILED
    assert "NotRegistered" in fcm_delivery.error_message
    device.refresh_from_db()
    assert device.is_active is False


def test_notification_api_endpoints_and_isolation(notif_setup):
    """API enforces authentication, user isolation, preferences, and device tokens."""
    staff_a = notif_setup["staff_a"]
    staff_b = notif_setup["staff_b"]
    store = notif_setup["store"]

    # Unauthenticated blocked
    anon = APIClient()
    assert anon.get("/api/v1/notifications/").status_code == 401

    notif_a, _ = dispatch_notification(
        recipient=staff_a,
        store=store,
        category=Notification.Category.TASK_ASSIGNED,
        title="A Görevi",
        body="Detay A",
        idempotency_key="api:a:1",
    )
    assert notif_a is not None

    client_a = _auth_client(staff_a)
    client_b = _auth_client(staff_b)

    # Staff A sees their notification and unread count
    list_resp = client_a.get("/api/v1/notifications/")
    assert list_resp.status_code == 200
    assert list_resp.json()["count"] == 1

    count_resp = client_a.get("/api/v1/notifications/unread-count/")
    assert count_resp.status_code == 200
    assert count_resp.json()["unread_count"] == 1

    # Staff B cannot access Staff A's notification or deliveries
    assert client_b.get("/api/v1/notifications/unread-count/").json()["unread_count"] == 0
    assert client_b.post(f"/api/v1/notifications/{notif_a.id}/read/").status_code == 404
    assert client_b.get(f"/api/v1/notifications/{notif_a.id}/deliveries/").status_code == 404

    # Staff A marks notification read and checks deliveries
    read_resp = client_a.post(f"/api/v1/notifications/{notif_a.id}/read/")
    assert read_resp.status_code == 200
    assert read_resp.json()["is_read"] is True
    assert client_a.get("/api/v1/notifications/unread-count/").json()["unread_count"] == 0

    deliv_resp = client_a.get(f"/api/v1/notifications/{notif_a.id}/deliveries/")
    assert deliv_resp.status_code == 200
    assert len(deliv_resp.json()) == 1
    assert deliv_resp.json()[0]["channel"] == "IN_APP"

    # Preferences GET & PATCH
    pref_get = client_a.get("/api/v1/notifications/preferences/")
    assert pref_get.status_code == 200
    assert pref_get.json()["push_enabled"] is True

    pref_patch = client_a.patch(
        "/api/v1/notifications/preferences/",
        {"push_enabled": False},
        format="json",
    )
    assert pref_patch.status_code == 200
    assert pref_patch.json()["push_enabled"] is False

    # Device register & deactivate
    reg_resp = client_a.post(
        "/api/v1/notifications/devices/",
        {"token": "device-tok-1", "platform": "ANDROID"},
        format="json",
    )
    assert reg_resp.status_code == 201
    assert reg_resp.json()["is_active"] is True

    deact_resp = client_a.post(
        "/api/v1/notifications/devices/deactivate/",
        {"token": "device-tok-1"},
        format="json",
    )
    assert deact_resp.status_code == 200
    assert deact_resp.json()["is_active"] is False


def test_task_and_expiry_scan_dispatch_idempotent_notifications(notif_setup):
    """StaffTask creation and expiry scan automatically dispatch notifications."""
    store = notif_setup["store"]
    manager = notif_setup["manager"]
    staff_a = notif_setup["staff_a"]
    lot = notif_setup["lot"]

    task = create_staff_task(
        actor=manager,
        lot_batch=lot,
        task_type=StaffTask.TaskType.PULL_FORWARD,
        assigned_to=staff_a,
    )
    assert Notification.objects.filter(
        recipient=staff_a,
        category=Notification.Category.TASK_ASSIGNED,
        idempotency_key=f"task_assigned:{task.id}",
    ).count() == 1

    # Expiry scan notifies store manager once per alert
    scan_now = datetime(2026, 12, 21, 10, 0, tzinfo=UTC)
    lot.expiration_date = date(2026, 12, 24)  # 3 days -> CRITICAL
    lot.save(update_fields=["expiration_date", "updated_at"])

    scan_store_expiry_alerts(store, now=scan_now, actor=manager)
    scan_store_expiry_alerts(store, now=scan_now + timedelta(hours=2), actor=manager)

    assert Notification.objects.filter(
        recipient=manager,
        category=Notification.Category.EXPIRY_ALERT,
    ).count() == 1
