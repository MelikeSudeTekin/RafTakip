"""Custom User model with store scoping and role-based access."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Application user with role and optional store assignment."""

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Admin"
        MANAGER = "MANAGER", "Manager"
        STAFF = "STAFF", "Staff"

    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.STAFF,
        db_index=True,
    )
    store = models.ForeignKey(
        "stores.Store",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="users",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["username", "id"]
        indexes = [
            models.Index(fields=["store", "role"], name="idx_user_store_role"),
        ]

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"
