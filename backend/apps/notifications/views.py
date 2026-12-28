"""API views for RafTakip notifications, preferences, and FCM device tokens."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import HasStoreAccess, IsStaffOrAbove
from apps.core.pagination import StandardResultsSetPagination
from apps.notifications.models import Notification
from apps.notifications.serializers import (
    DeviceTokenDeactivateSerializer,
    DeviceTokenRegisterSerializer,
    DeviceTokenSerializer,
    NotificationDeliverySerializer,
    NotificationPreferenceSerializer,
    NotificationSerializer,
    ReadAllResponseSerializer,
    UnreadCountSerializer,
)
from apps.notifications.services import (
    deactivate_device_token,
    get_or_create_preference,
    mark_all_notifications_read,
    mark_notification_read,
    register_device_token,
    update_preference,
)


class NotificationListView(generics.ListAPIView):
    """List in-app notifications for the authenticated user."""

    serializer_class = NotificationSerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = (
            Notification.objects.filter(recipient=self.request.user)
            .prefetch_related("deliveries")
            .order_by("-created_at", "-id")
        )
        unread_only = (self.request.query_params.get("unread_only") or "").strip().lower()
        if unread_only == "true":
            queryset = queryset.filter(is_read=False)
        category = (self.request.query_params.get("category") or "").strip().upper()
        if category:
            queryset = queryset.filter(category=category)
        return queryset


class NotificationUnreadCountView(APIView):
    """Return unread notification count for the authenticated user."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(responses=UnreadCountSerializer)
    def get(self, request: Request) -> Response:
        count = Notification.objects.filter(recipient=request.user, is_read=False).count()
        return Response({"unread_count": count}, status=status.HTTP_200_OK)


class NotificationMarkReadView(APIView):
    """Mark a single notification owned by the authenticated user as read."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(request=None, responses=NotificationSerializer)
    def post(self, request: Request, notification_id: int) -> Response:
        notification = mark_notification_read(
            user=request.user,
            notification_id=notification_id,
        )
        return Response(NotificationSerializer(notification).data, status=status.HTTP_200_OK)


class NotificationMarkAllReadView(APIView):
    """Mark all unread notifications for the authenticated user as read."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(request=None, responses=ReadAllResponseSerializer)
    def post(self, request: Request) -> Response:
        marked_count = mark_all_notifications_read(user=request.user)
        return Response({"marked_count": marked_count}, status=status.HTTP_200_OK)


class NotificationDeliveryListView(generics.ListAPIView):
    """List delivery records for a notification owned by the authenticated user."""

    serializer_class = NotificationDeliverySerializer
    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    def get_queryset(self):
        notification_id = self.kwargs["notification_id"]
        notification = generics.get_object_or_404(
            Notification,
            id=notification_id,
            recipient=self.request.user,
        )
        return notification.deliveries.all().order_by("id")


class NotificationPreferenceView(APIView):
    """Read or update notification preferences for the authenticated user."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(responses=NotificationPreferenceSerializer)
    def get(self, request: Request) -> Response:
        pref = get_or_create_preference(request.user)
        return Response(NotificationPreferenceSerializer(pref).data, status=status.HTTP_200_OK)

    @extend_schema(
        request=NotificationPreferenceSerializer,
        responses=NotificationPreferenceSerializer,
    )
    def patch(self, request: Request) -> Response:
        serializer = NotificationPreferenceSerializer(data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        pref = update_preference(request.user, **serializer.validated_data)
        return Response(NotificationPreferenceSerializer(pref).data, status=status.HTTP_200_OK)


class DeviceTokenRegisterView(APIView):
    """Register or reactivate an FCM device token for the authenticated user."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=DeviceTokenRegisterSerializer,
        responses={201: DeviceTokenSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = DeviceTokenRegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device = register_device_token(
            user=request.user,
            token=serializer.validated_data["token"],
            platform=serializer.validated_data["platform"],
        )
        return Response(DeviceTokenSerializer(device).data, status=status.HTTP_201_CREATED)


class DeviceTokenDeactivateView(APIView):
    """Deactivate an FCM device token for the authenticated user."""

    permission_classes = [IsStaffOrAbove, HasStoreAccess]

    @extend_schema(
        request=DeviceTokenDeactivateSerializer,
        responses=DeviceTokenSerializer,
    )
    def post(self, request: Request) -> Response:
        serializer = DeviceTokenDeactivateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        device = deactivate_device_token(
            user=request.user,
            token=serializer.validated_data["token"],
        )
        return Response(DeviceTokenSerializer(device).data, status=status.HTTP_200_OK)
