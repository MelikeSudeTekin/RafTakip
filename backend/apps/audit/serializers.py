"""Serializers for read-only AuditLog API."""

from __future__ import annotations

from rest_framework import serializers

from apps.audit.models import AuditLog


class AuditLogSerializer(serializers.ModelSerializer):
    """Read-only serializer for immutable AuditLog entries."""

    store_name = serializers.CharField(source="store.name", read_only=True, default=None)
    actor_username = serializers.CharField(
        source="actor.username", read_only=True, default=None
    )

    class Meta:
        model = AuditLog
        fields = [
            "id",
            "store",
            "store_name",
            "actor",
            "actor_username",
            "action",
            "entity_type",
            "entity_id",
            "metadata",
            "created_at",
        ]
        read_only_fields = fields
