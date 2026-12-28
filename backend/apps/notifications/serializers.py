"""DRF serializers for notification inbox, preferences, device tokens, and deliveries."""

from __future__ import annotations

from rest_framework import serializers

from apps.notifications.models import (
    DeviceToken,
    Notification,
    NotificationDelivery,
    NotificationPreference,
)


class NotificationDeliverySerializer(serializers.ModelSerializer):
    """Read-only serializer for per-channel notification delivery status."""

    class Meta:
        model = NotificationDelivery
        fields = [
            "id",
            "channel",
            "device_token_id",
            "status",
            "provider_message_id",
            "error_message",
            "attempted_at",
            "created_at",
        ]
        read_only_fields = fields


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for user in-app notifications with delivery summary."""

    deliveries = NotificationDeliverySerializer(many=True, read_only=True)

    class Meta:
        model = Notification
        fields = [
            "id",
            "store_id",
            "category",
            "title",
            "body",
            "payload",
            "is_read",
            "read_at",
            "created_at",
            "deliveries",
        ]
        read_only_fields = fields


class NotificationPreferenceSerializer(serializers.ModelSerializer):
    """Serializer for reading and updating user notification preferences."""

    class Meta:
        model = NotificationPreference
        fields = [
            "in_app_enabled",
            "push_enabled",
            "expiry_alerts_enabled",
            "task_alerts_enabled",
            "updated_at",
        ]
        read_only_fields = ["updated_at"]


class DeviceTokenRegisterSerializer(serializers.Serializer):
    """Serializer for registering or refreshing an FCM device token."""

    token = serializers.CharField(max_length=255, trim_whitespace=True)
    platform = serializers.ChoiceField(
        choices=DeviceToken.Platform.choices,
        default=DeviceToken.Platform.ANDROID,
    )


class DeviceTokenDeactivateSerializer(serializers.Serializer):
    """Serializer for deactivating an FCM device token."""

    token = serializers.CharField(max_length=255, trim_whitespace=True)


class DeviceTokenSerializer(serializers.ModelSerializer):
    """Read serializer for registered device tokens."""

    class Meta:
        model = DeviceToken
        fields = [
            "id",
            "token",
            "platform",
            "is_active",
            "last_seen_at",
            "created_at",
        ]
        read_only_fields = fields


class UnreadCountSerializer(serializers.Serializer):
    """Response serializer for unread notification count."""

    unread_count = serializers.IntegerField()


class ReadAllResponseSerializer(serializers.Serializer):
    """Response serializer for mark-all-read action."""

    marked_count = serializers.IntegerField()
