"""Business logic services for in-app notifications, preferences, and FCM delivery."""

from __future__ import annotations

from typing import Any

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.exceptions import NotFound, ValidationError

from apps.accounts.models import User
from apps.notifications.fcm_adapter import BaseFCMAdapter, FCMMessage, get_fcm_adapter
from apps.notifications.models import (
    DeviceToken,
    Notification,
    NotificationDelivery,
    NotificationPreference,
)
from apps.stores.models import Store


def get_or_create_preference(user: User) -> NotificationPreference:
    """Return the user's NotificationPreference, creating defaults if absent."""
    pref, _ = NotificationPreference.objects.get_or_create(user=user)
    return pref


@transaction.atomic
def update_preference(
    user: User,
    *,
    in_app_enabled: bool | None = None,
    push_enabled: bool | None = None,
    expiry_alerts_enabled: bool | None = None,
    task_alerts_enabled: bool | None = None,
) -> NotificationPreference:
    """Update notification channel/category preferences for a user."""
    pref = get_or_create_preference(user)
    updated_fields: list[str] = []

    field_updates = {
        "in_app_enabled": in_app_enabled,
        "push_enabled": push_enabled,
        "expiry_alerts_enabled": expiry_alerts_enabled,
        "task_alerts_enabled": task_alerts_enabled,
    }
    for field_name, value in field_updates.items():
        if value is not None and getattr(pref, field_name) != value:
            setattr(pref, field_name, value)
            updated_fields.append(field_name)

    if updated_fields:
        updated_fields.append("updated_at")
        pref.save(update_fields=updated_fields)
    return pref


@transaction.atomic
def register_device_token(
    *,
    user: User,
    token: str,
    platform: str = DeviceToken.Platform.ANDROID,
) -> DeviceToken:
    """Register or reactivate an FCM device token for the given user."""
    cleaned_token = token.strip()
    if not cleaned_token:
        raise ValidationError({"token": "Cihaz token alanı boş olamaz."})

    device, _ = DeviceToken.objects.update_or_create(
        token=cleaned_token,
        defaults={
            "user": user,
            "platform": platform,
            "is_active": True,
        },
    )
    return device


@transaction.atomic
def deactivate_device_token(*, user: User, token: str) -> DeviceToken:
    """Deactivate an FCM device token belonging to the user."""
    cleaned_token = token.strip()
    if not cleaned_token:
        raise ValidationError({"token": "Cihaz token alanı boş olamaz."})

    device = DeviceToken.objects.filter(user=user, token=cleaned_token).first()
    if not device:
        raise NotFound("Kayıtlı cihaz token'ı bulunamadı.")

    if device.is_active:
        device.is_active = False
        device.save(update_fields=["is_active", "last_seen_at"])
    return device


def _is_category_enabled(pref: NotificationPreference, category: str) -> bool:
    """Check whether the given notification category is enabled in preferences."""
    if category == Notification.Category.EXPIRY_ALERT:
        return pref.expiry_alerts_enabled
    if category == Notification.Category.TASK_ASSIGNED:
        return pref.task_alerts_enabled
    return True


def _serialize_fcm_data(payload: dict[str, Any], notification: Notification) -> dict[str, str]:
    """Convert notification metadata into string-valued FCM data dictionary."""
    data: dict[str, str] = {
        "notification_id": str(notification.id),
        "category": notification.category,
    }
    for key, value in (payload or {}).items():
        if value is not None:
            data[str(key)] = str(value)
    return data


def dispatch_notification(
    *,
    recipient: User,
    category: str,
    title: str,
    body: str,
    idempotency_key: str,
    store: Store | None = None,
    payload: dict[str, Any] | None = None,
    fcm_adapter: BaseFCMAdapter | None = None,
) -> tuple[Notification | None, bool]:
    """Create an idempotent notification and deliver via enabled channels.

    Returns ``(notification, created)``. When blocked by user preferences,
    returns ``(None, False)``. When a notification with ``idempotency_key``
    already exists, returns ``(existing_notification, False)`` without
    re-delivering.
    """
    if not recipient.is_active:
        return None, False

    cleaned_key = idempotency_key.strip()
    if not cleaned_key:
        raise ValidationError({"idempotency_key": "Idempotency anahtarı zorunludur."})

    pref = get_or_create_preference(recipient)
    if not _is_category_enabled(pref, category):
        return None, False

    existing = Notification.objects.filter(idempotency_key=cleaned_key).first()
    if existing is not None:
        return existing, False

    try:
        with transaction.atomic():
            notification = Notification.objects.create(
                store=store,
                recipient=recipient,
                category=category,
                title=title[:160],
                body=body,
                payload=payload or {},
                idempotency_key=cleaned_key,
            )
    except IntegrityError:
        existing = Notification.objects.get(idempotency_key=cleaned_key)
        return existing, False

    now = timezone.now()

    # 1. In-app delivery record
    if pref.in_app_enabled:
        NotificationDelivery.objects.create(
            notification=notification,
            channel=NotificationDelivery.Channel.IN_APP,
            status=NotificationDelivery.Status.SENT,
            attempted_at=now,
        )
    else:
        NotificationDelivery.objects.create(
            notification=notification,
            channel=NotificationDelivery.Channel.IN_APP,
            status=NotificationDelivery.Status.SKIPPED,
            error_message="Kullanıcı tercihi: uygulama içi bildirim kapalı.",
            attempted_at=now,
        )

    # 2. FCM push delivery records for active user devices
    active_tokens = list(
        DeviceToken.objects.filter(user=recipient, is_active=True).order_by("id")
    )
    if active_tokens:
        adapter = fcm_adapter or get_fcm_adapter()
        fcm_data = _serialize_fcm_data(notification.payload, notification)

        for device in active_tokens:
            if not pref.push_enabled:
                NotificationDelivery.objects.create(
                    notification=notification,
                    channel=NotificationDelivery.Channel.FCM,
                    device_token=device,
                    status=NotificationDelivery.Status.SKIPPED,
                    error_message="Kullanıcı tercihi: push bildirim kapalı.",
                    attempted_at=now,
                )
                continue

            result = adapter.send(
                FCMMessage(
                    token=device.token,
                    title=notification.title,
                    body=notification.body,
                    data=fcm_data,
                )
            )
            if result.skipped:
                delivery_status = NotificationDelivery.Status.SKIPPED
            elif result.success:
                delivery_status = NotificationDelivery.Status.SENT
            else:
                delivery_status = NotificationDelivery.Status.FAILED

            NotificationDelivery.objects.create(
                notification=notification,
                channel=NotificationDelivery.Channel.FCM,
                device_token=device,
                status=delivery_status,
                provider_message_id=result.provider_message_id,
                error_message=result.error_message,
                attempted_at=timezone.now(),
            )
            if result.deactivate_token and device.is_active:
                device.is_active = False
                device.save(update_fields=["is_active", "last_seen_at"])

    return notification, True


@transaction.atomic
def mark_notification_read(*, user: User, notification_id: int) -> Notification:
    """Mark a single notification owned by ``user`` as read."""
    notification = Notification.objects.filter(id=notification_id, recipient=user).first()
    if not notification:
        raise NotFound("Bildirim bulunamadı.")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = timezone.now()
        notification.save(update_fields=["is_read", "read_at"])
    return notification


@transaction.atomic
def mark_all_notifications_read(*, user: User) -> int:
    """Mark all unread notifications owned by ``user`` as read; return updated count."""
    now = timezone.now()
    return Notification.objects.filter(recipient=user, is_read=False).update(
        is_read=True,
        read_at=now,
    )
