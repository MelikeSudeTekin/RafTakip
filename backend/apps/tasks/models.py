"""StaffTask model for operational shelf and expiry actions."""

from django.conf import settings
from django.db import models


class StaffTask(models.Model):
    """Operational task assigned to store staff for a specific lot batch."""

    class TaskType(models.TextChoices):
        CHECK_SHELF = "CHECK_SHELF", "Check Shelf"
        PULL_FORWARD = "PULL_FORWARD", "Pull Forward (FEFO)"
        REMOVE_FROM_SHELF = "REMOVE_FROM_SHELF", "Remove From Shelf"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        related_name="staff_tasks",
    )
    lot_batch = models.ForeignKey(
        "inventory.LotBatch",
        on_delete=models.PROTECT,
        related_name="staff_tasks",
    )
    task_type = models.CharField(max_length=24, choices=TaskType.choices)
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="assigned_tasks",
    )
    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="created_tasks",
    )
    note = models.TextField(blank=True, default="")
    due_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["store", "status", "due_at"], name="idx_task_store_status_due"),
            models.Index(fields=["assigned_to", "status"], name="idx_task_assignee_status"),
        ]

    def __str__(self) -> str:
        return f"{self.task_type} [{self.status}] -> {self.assigned_to_id}"
