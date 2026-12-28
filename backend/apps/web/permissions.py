"""Role-based and store-scoped access helpers for Django web views."""

from __future__ import annotations

from collections.abc import Callable
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.http import HttpRequest, HttpResponse
from django.shortcuts import render

from apps.accounts.models import User
from apps.accounts.permissions import user_has_active_store


def user_can_access_web(user: User) -> bool:
    """Return True if the user is active and has valid role/store access."""
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if user.role == User.Role.ADMIN:
        return True
    return user_has_active_store(user)


def web_role_required(*allowed_roles: str) -> Callable:
    """Require authenticated, active, store-valid user with one of allowed_roles."""

    def decorator(view_func: Callable) -> Callable:
        @login_required
        @wraps(view_func)
        def _wrapped(request: HttpRequest, *args, **kwargs) -> HttpResponse:
            user = request.user
            if not user_can_access_web(user) or user.role not in allowed_roles:
                return render(
                    request,
                    "web/403.html",
                    {"error_message": "Bu sayfaya veya işleme erişim yetkiniz yok."},
                    status=403,
                )
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator
