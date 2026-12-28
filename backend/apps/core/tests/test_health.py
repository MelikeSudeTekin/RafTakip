"""Tests for core endpoints and security defaults."""

from django.conf import settings
from django.test import Client


def test_health_check_returns_ok() -> None:
    """Health endpoint returns 200 OK with minimal payload."""
    client = Client()
    response = client.get("/api/v1/health/")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_drf_default_permission_is_authenticated() -> None:
    """Default DRF permission must deny anonymous access unless overridden."""
    default_perms = settings.REST_FRAMEWORK["DEFAULT_PERMISSION_CLASSES"]
    assert default_perms == ["rest_framework.permissions.IsAuthenticated"]
