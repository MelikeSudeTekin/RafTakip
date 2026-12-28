"""Service helpers for recording immutable audit trail entries."""

from __future__ import annotations

from typing import Any

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.stores.models import Store

SENSITIVE_METADATA_KEYS = frozenset(
    {
        "password",
        "token",
        "access",
        "refresh",
        "secret",
        "email",
        "first_name",
        "last_name",
    }
)


def _sanitize_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Strip sensitive or PII keys before persisting audit metadata."""
    if not metadata:
        return {}
    cleaned: dict[str, Any] = {}
    for key, value in metadata.items():
        if str(key).lower() in SENSITIVE_METADATA_KEYS:
            continue
        if isinstance(value, dict):
            cleaned[key] = _sanitize_metadata(value)
        else:
            cleaned[key] = value
    return cleaned


def record_audit_log(
    *,
    action: str,
    entity_type: str,
    entity_id: int | str,
    store: Store | None = None,
    actor: User | None = None,
    metadata: dict[str, Any] | None = None,
) -> AuditLog:
    """Create an immutable AuditLog entry for a critical domain action."""
    actor_obj = actor if (actor is not None and getattr(actor, "is_authenticated", False)) else None
    return AuditLog.objects.create(
        store=store,
        actor=actor_obj,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        metadata=_sanitize_metadata(metadata),
    )
