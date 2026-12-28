"""Role-based and store-scoped permission classes for RafTakip."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from apps.accounts.models import User


def user_has_active_store(user: Any) -> bool:
    """Return True if the user is ADMIN or has an active assigned store."""
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.role == User.Role.ADMIN:
        return True
    return bool(user.store_id and user.store and user.store.is_active)


def resolve_object_store_id(obj: Any) -> int | None:
    """Extract store_id from a Store instance or store-scoped model instance."""
    if hasattr(obj, "store_id"):
        return obj.store_id
    # Store model itself uses pk/id
    if obj.__class__.__name__ == "Store":
        return obj.pk
    return None


def filter_queryset_by_store(
    queryset: QuerySet,
    user: User,
    store_field: str = "store_id",
) -> QuerySet:
    """Restrict a queryset to the user's assigned store unless the user is ADMIN."""
    if not user.is_authenticated or not user.is_active:
        return queryset.none()
    if user.role == User.Role.ADMIN:
        return queryset
    if not user_has_active_store(user):
        return queryset.none()
    return queryset.filter(**{store_field: user.store_id})


class BaseRolePermission(BasePermission):
    """Base permission checking authentication, active status, role, and store scope."""

    allowed_roles: tuple[str, ...] = ()
    require_store_for_non_admin: bool = True

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.role not in self.allowed_roles:
            return False
        if self.require_store_for_non_admin and user.role != User.Role.ADMIN:
            return user_has_active_store(user)
        return True


class IsAdmin(BaseRolePermission):
    """Allow access only to active ADMIN users."""

    allowed_roles = (User.Role.ADMIN,)


class IsManagerOrAdmin(BaseRolePermission):
    """Allow access to ADMIN or store-assigned active MANAGER users."""

    allowed_roles = (User.Role.ADMIN, User.Role.MANAGER)


class IsStaffOrAbove(BaseRolePermission):
    """Allow access to ADMIN, or store-assigned active MANAGER/STAFF users."""

    allowed_roles = (User.Role.ADMIN, User.Role.MANAGER, User.Role.STAFF)


class HasStoreAccess(BasePermission):
    """Enforce store-level isolation for non-ADMIN users on views and objects."""

    message = "Bu mağaza kapsamındaki kaynağa erişim yetkiniz yok."

    def has_permission(self, request: Request, view: APIView) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.role == User.Role.ADMIN:
            return True
        if not user_has_active_store(user):
            return False

        # If a store_id is explicitly provided in URL kwargs, query params, or payload,
        # verify it matches the user's assigned store.
        requested_store_id = (
            view.kwargs.get("store_id")
            or request.query_params.get("store_id")
            or (request.data.get("store") if isinstance(request.data, dict) else None)
            or (request.data.get("store_id") if isinstance(request.data, dict) else None)
        )
        if requested_store_id is not None and str(requested_store_id) != "":
            return str(requested_store_id) == str(user.store_id)
        return True

    def has_object_permission(self, request: Request, view: APIView, obj: Any) -> bool:
        user = request.user
        if not user or not user.is_authenticated or not user.is_active:
            return False
        if user.role == User.Role.ADMIN:
            return True
        if not user_has_active_store(user):
            return False
        obj_store_id = resolve_object_store_id(obj)
        if obj_store_id is None:
            return False
        return obj_store_id == user.store_id
