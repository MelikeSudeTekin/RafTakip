"""AppConfig for RafTakip integrations."""

from django.apps import AppConfig


class IntegrationsConfig(AppConfig):
    """Configuration for OCR prototype and POS contract/sandbox integrations."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.integrations"
    verbose_name = "Entegrasyonlar"
