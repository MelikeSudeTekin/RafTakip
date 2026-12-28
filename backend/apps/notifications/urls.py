"""URL routing for RafTakip notifications API."""

from django.urls import path

from apps.notifications.views import (
    DeviceTokenDeactivateView,
    DeviceTokenRegisterView,
    NotificationDeliveryListView,
    NotificationListView,
    NotificationMarkAllReadView,
    NotificationMarkReadView,
    NotificationPreferenceView,
    NotificationUnreadCountView,
)

urlpatterns = [
    path("", NotificationListView.as_view(), name="notification-list"),
    path("unread-count/", NotificationUnreadCountView.as_view(), name="notification-unread-count"),
    path("read-all/", NotificationMarkAllReadView.as_view(), name="notification-read-all"),
    path(
        "<int:notification_id>/read/",
        NotificationMarkReadView.as_view(),
        name="notification-read",
    ),
    path(
        "<int:notification_id>/deliveries/",
        NotificationDeliveryListView.as_view(),
        name="notification-deliveries",
    ),
    path("preferences/", NotificationPreferenceView.as_view(), name="notification-preferences"),
    path("devices/", DeviceTokenRegisterView.as_view(), name="notification-device-register"),
    path(
        "devices/deactivate/",
        DeviceTokenDeactivateView.as_view(),
        name="notification-device-deactivate",
    ),
]
