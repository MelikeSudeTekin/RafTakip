"""Catalog app configuration."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Configuration for categories and products."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
