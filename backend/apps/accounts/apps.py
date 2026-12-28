"""Accounts app configuration."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configuration for user accounts and roles."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
