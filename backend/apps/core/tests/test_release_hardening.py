"""Tests for release hardening: readiness, prod settings, JWT & logging defaults."""

from __future__ import annotations

import importlib
import sys
from datetime import timedelta
from unittest.mock import patch

import pytest
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import DatabaseError
from django.test import Client


@pytest.mark.django_db
def test_readiness_check_returns_ready() -> None:
    """Readiness endpoint returns 200 OK when database is reachable."""
    client = Client()
    response = client.get("/api/v1/ready/")
    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_readiness_check_returns_503_on_db_error() -> None:
    """Readiness endpoint returns 503 without leaking internal error details."""
    client = Client()
    with patch("apps.core.views.connection.cursor", side_effect=DatabaseError("secret dsn")):
        response = client.get("/api/v1/ready/")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
    assert "secret dsn" not in response.content.decode("utf-8")


def test_jwt_and_logging_security_defaults() -> None:
    """JWT rotation/blacklist and structured logging must be enabled."""
    assert settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"] <= timedelta(minutes=15)
    assert settings.SIMPLE_JWT["ROTATE_REFRESH_TOKENS"] is True
    assert settings.SIMPLE_JWT["BLACKLIST_AFTER_ROTATION"] is True
    assert "console" in settings.LOGGING["handlers"]
    assert "apps" in settings.LOGGING["loggers"]


def test_prod_settings_rejects_weak_secret_and_empty_hosts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Production settings fail fast when secret key or allowed hosts are invalid."""
    monkeypatch.setenv("DJANGO_SECRET_KEY", "change-me-short")
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "api.raftakip.example")
    for mod in ("config.settings.base", "config.settings.prod"):
        sys.modules.pop(mod, None)
    with pytest.raises(ImproperlyConfigured):
        importlib.import_module("config.settings.prod")

    monkeypatch.setenv("DJANGO_SECRET_KEY", "a" * 50)
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "")
    for mod in ("config.settings.base", "config.settings.prod"):
        sys.modules.pop(mod, None)
    with pytest.raises(ImproperlyConfigured):
        importlib.import_module("config.settings.prod")


def test_prod_settings_enforces_https_and_security_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Production settings enable DEBUG=False, HTTPS cookies, and HSTS."""
    monkeypatch.setenv(
        "DJANGO_SECRET_KEY",
        "prod-strong-secret-key-at-least-50-characters-long-12345",
    )
    monkeypatch.setenv("DJANGO_ALLOWED_HOSTS", "api.raftakip.example")
    for mod in ("config.settings.base", "config.settings.prod"):
        sys.modules.pop(mod, None)
    prod = importlib.import_module("config.settings.prod")

    assert prod.DEBUG is False
    assert prod.ALLOWED_HOSTS == ["api.raftakip.example"]
    assert prod.SESSION_COOKIE_SECURE is True
    assert prod.CSRF_COOKIE_SECURE is True
    assert prod.SECURE_CONTENT_TYPE_NOSNIFF is True
    assert prod.X_FRAME_OPTIONS == "DENY"
    assert prod.SECURE_HSTS_SECONDS == 31536000
    assert prod.SECURE_HSTS_INCLUDE_SUBDOMAINS is True
    assert prod.SECURE_HSTS_PRELOAD is True

    for mod in ("config.settings.base", "config.settings.prod"):
        sys.modules.pop(mod, None)
