"""Read-only Django admin configuration for AuditLog."""

from django.contrib import admin

from apps.audit.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Expose AuditLog in admin as strictly read-only."""

    list_display = ("id", "created_at", "store", "actor", "action", "entity_type", "entity_id")
    list_filter = ("action", "entity_type", "store")
    search_fields = ("action", "entity_type", "entity_id", "actor__username")
    readonly_fields = (
        "store",
        "actor",
        "action",
        "entity_type",
        "entity_id",
        "metadata",
        "created_at",
    )

    def has_add_permission(self, request) -> bool:
        return False

    def has_change_permission(self, request, obj=None) -> bool:
        return False

    def has_delete_permission(self, request, obj=None) -> bool:
        return False
