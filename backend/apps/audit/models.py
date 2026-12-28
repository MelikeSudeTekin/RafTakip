"""Immutable AuditLog model for traceability."""

from django.conf import settings
from django.db import models


class AuditLogQuerySet(models.QuerySet):
    """QuerySet that prevents bulk updates and deletions on audit logs."""

    def update(self, **kwargs) -> int:
        raise ValueError("AuditLog records are immutable and cannot be updated.")

    def delete(self) -> tuple[int, dict[str, int]]:
        raise ValueError("AuditLog records are immutable and cannot be deleted.")


class AuditLog(models.Model):
    """Append-only audit trail record for critical store actions."""

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=64, db_index=True)
    entity_type = models.CharField(max_length=64, db_index=True)
    entity_id = models.CharField(max_length=64, db_index=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    objects = AuditLogQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["store", "created_at"], name="idx_audit_store_created"),
            models.Index(fields=["entity_type", "entity_id"], name="idx_audit_entity"),
        ]

    def save(self, *args, **kwargs) -> None:
        if not self._state.adding:
            raise ValueError("AuditLog records are immutable and cannot be updated.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs) -> tuple[int, dict[str, int]]:
        raise ValueError("AuditLog records are immutable and cannot be deleted.")

    def __str__(self) -> str:
        return f"{self.action} on {self.entity_type}:{self.entity_id}"
