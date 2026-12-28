"""POS provider contract and sandbox adapter for RafTakip.

IMPORTANT: SandboxPOSAdapter is a deterministic test/discovery implementation.
Live POS provider integration requires provider credentials, webhook signing
secrets, and reconciliation agreement outside the MVP/sandbox scope.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class POSSaleLine:
    """Single item line in a POS sale event."""

    barcode: str
    quantity: int


@dataclass(frozen=True)
class POSSaleEvent:
    """Normalized POS sale contract payload."""

    provider: str
    external_transaction_id: str
    occurred_at: datetime
    lines: list[POSSaleLine]
    is_sandbox: bool = True
    signature: str = ""


@dataclass(frozen=True)
class POSAdapterAck:
    """Acknowledgment returned by a POS adapter after contract validation."""

    accepted: bool
    is_sandbox: bool
    provider: str
    external_transaction_id: str
    message: str
    warnings: list[str] = field(default_factory=list)


class BasePOSAdapter(Protocol):
    """Protocol for POS provider adapters."""

    provider_name: str

    def verify_signature(self, *, payload_bytes: bytes, signature: str) -> bool:
        """Verify provider webhook/event HMAC signature."""
        ...

    def parse_sale_event(self, payload: dict) -> POSSaleEvent:
        """Validate and normalize a provider sale event into POSSaleEvent."""
        ...

    def acknowledge(self, event: POSSaleEvent) -> POSAdapterAck:
        """Return a contract acknowledgment for the processed event."""
        ...


class SandboxPOSAdapter:
    """Deterministic sandbox POS adapter for contract and FEFO reconciliation tests."""

    provider_name = "sandbox_pos_v1"

    def __init__(self, *, shared_secret: str = "sandbox-pos-secret") -> None:
        self.shared_secret = shared_secret

    def verify_signature(self, *, payload_bytes: bytes, signature: str) -> bool:
        """Verify HMAC-SHA256 signature when provided; sandbox allows empty in test mode."""
        if not signature:
            return False
        expected = hmac.new(
            self.shared_secret.encode("utf-8"),
            payload_bytes,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(expected, signature.strip().lower())

    def parse_sale_event(self, payload: dict) -> POSSaleEvent:
        lines = [
            POSSaleLine(
                barcode=str(item["barcode"]).strip(),
                quantity=int(item["quantity"]),
            )
            for item in payload.get("lines", [])
        ]
        return POSSaleEvent(
            provider=self.provider_name,
            external_transaction_id=str(payload["external_transaction_id"]).strip(),
            occurred_at=payload["occurred_at"],
            lines=lines,
            is_sandbox=True,
            signature=str(payload.get("signature", "")),
        )

    def acknowledge(self, event: POSSaleEvent) -> POSAdapterAck:
        return POSAdapterAck(
            accepted=True,
            is_sandbox=True,
            provider=self.provider_name,
            external_transaction_id=event.external_transaction_id,
            message="Sandbox POS satış olayı sözleşme doğrulamasından geçti.",
            warnings=["Bu kayıt sandbox ortamına aittir; gerçek kasa bağlantısı değildir."],
        )
