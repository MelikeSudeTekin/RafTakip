"""Store model for RafTakip."""

from django.db import models
from django.db.models import F, Q


class Store(models.Model):
    """Represents a retail store with its own timezone and expiry thresholds."""

    name = models.CharField(max_length=150)
    code = models.CharField(max_length=32, unique=True)
    timezone = models.CharField(max_length=64, default="Europe/Istanbul")
    warning_days = models.PositiveIntegerField(default=7)
    critical_days = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name", "id"]
        constraints = [
            models.CheckConstraint(
                condition=Q(critical_days__gte=1),
                name="ck_store_critical_days_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(warning_days__gte=F("critical_days")),
                name="ck_store_warning_gte_critical",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.code} - {self.name}"
