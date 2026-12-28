"""Django admin registration for notification models."""

from django.contrib import admin

from apps.notifications.models import (
    DeviceToken,
    Notification,
    NotificationDelivery,
    NotificationPreference,
)


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "in_app_enabled",
        "push_enabled",
        "expiry_alerts_enabled",
        "task_alerts_enabled",
        "updated_at",
    )
    search_fields = ("user__username", "user__email")


@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = ("user", "platform", "is_active", "last_seen_at")
    list_filter = ("platform", "is_active")
    search_fields = ("user__username", "token")


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("id", "recipient", "store", "category", "title", "is_read", "created_at")
    list_filter = ("category", "is_read")
    search_fields = ("recipient__username", "title", "idempotency_key")
    readonly_fields = ("idempotency_key", "created_at", "read_at")


@admin.register(NotificationDelivery)
class NotificationDeliveryAdmin(admin.ModelAdmin):
    list_display = ("id", "notification", "channel", "status", "attempted_at")
    list_filter = ("channel", "status")
    readonly_fields = ("created_at", "attempted_at")
