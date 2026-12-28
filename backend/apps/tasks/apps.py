"""Tasks app configuration."""

from django.apps import AppConfig


class TasksConfig(AppConfig):
    """Configuration for staff tasks."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tasks"
