"""AppConfig for RafTakip web dashboard."""

from django.apps import AppConfig


class WebConfig(AppConfig):
    """Configuration for the Django Templates + HTMX web panel."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.web"
    verbose_name = "Yönetici Web Paneli"
