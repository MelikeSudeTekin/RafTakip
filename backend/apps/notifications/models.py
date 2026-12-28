"""Notification, preference, device token, and delivery tracking models."""

from __future__ import annotations

from django.conf import settings
from django.db import models


class NotificationPreference(models.Model):
    """Per-user channel and category preferences for notifications."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preference",
    )
    in_app_enabled = models.BooleanField(default=True)
    push_enabled = models.BooleanField(default=True)
    expiry_alerts_enabled = models.BooleanField(default=True)
    task_alerts_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["user_id"]

    def __str__(self) -> str:
        return (
            f"NotificationPreference(user={self.user_id}, "
            f"in_app={self.in_app_enabled}, push={self.push_enabled})"
        )


class DeviceToken(models.Model):
    """Registered FCM push notification device token for a user."""

    class Platform(models.TextChoices):
        ANDROID = "ANDROID", "Android"
        IOS = "IOS", "iOS"
        WEB = "WEB", "Web"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="device_tokens",
    )
    token = models.CharField(max_length=255, unique=True)
    platform = models.CharField(
        max_length=16,
        choices=Platform.choices,
        default=Platform.ANDROID,
    )
    is_active = models.BooleanField(default=True, db_index=True)
    last_seen_at = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-last_seen_at", "-id"]
        indexes = [
            models.Index(fields=["user", "is_active"], name="idx_devicetoken_user_active"),
        ]

    def __str__(self) -> str:
        return (
            f"DeviceToken(user={self.user_id}, "
            f"platform={self.platform}, active={self.is_active})"
        )


class Notification(models.Model):
    """Idempotent in-app/push notification record for a recipient."""

    class Category(models.TextChoices):
        EXPIRY_ALERT = "EXPIRY_ALERT", "Expiry Alert"
        TASK_ASSIGNED = "TASK_ASSIGNED", "Task Assigned"
        SYSTEM = "SYSTEM", "System"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="notifications",
    )
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(
        max_length=24,
        choices=Category.choices,
        default=Category.SYSTEM,
        db_index=True,
    )
    title = models.CharField(max_length=160)
    body = models.TextField()
    payload = models.JSONField(default=dict, blank=True)
    idempotency_key = models.CharField(max_length=160, unique=True)
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["recipient", "is_read", "created_at"],
                name="idx_notif_recip_read",
            ),
            models.Index(fields=["store", "category", "created_at"], name="idx_notif_store_cat"),
        ]

    def __str__(self) -> str:
        return f"Notification({self.category} -> user={self.recipient_id}, read={self.is_read})"


class NotificationDelivery(models.Model):
    """Per-channel (in-app or FCM device) delivery attempt and status."""

    class Channel(models.TextChoices):
        IN_APP = "IN_APP", "In-App"
        FCM = "FCM", "FCM Push"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        SENT = "SENT", "Sent"
        FAILED = "FAILED", "Failed"
        SKIPPED = "SKIPPED", "Skipped"

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name="deliveries",
    )
    channel = models.CharField(max_length=16, choices=Channel.choices, db_index=True)
    device_token = models.ForeignKey(
        DeviceToken,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="deliveries",
    )
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    provider_message_id = models.CharField(max_length=160, blank=True, default="")
    error_message = models.TextField(blank=True, default="")
    attempted_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["notification", "channel", "status"],
                name="idx_delivery_notif_chan_stat",
            ),
        ]

    def __str__(self) -> str:
        return f"Delivery({self.channel}:{self.status} for notif={self.notification_id})"
