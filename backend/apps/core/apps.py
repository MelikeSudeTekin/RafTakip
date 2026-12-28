"""Core app configuration."""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    """Configuration for core utilities and health endpoints."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
