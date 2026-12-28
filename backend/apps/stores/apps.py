"""Stores app configuration."""

from django.apps import AppConfig


class StoresConfig(AppConfig):
    """Configuration for store management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.stores"
