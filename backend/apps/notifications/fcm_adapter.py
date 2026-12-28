"""FCM push notification adapter interface and implementations."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Protocol

from django.conf import settings
from django.utils.module_loading import import_string


@dataclass(frozen=True)
class FCMMessage:
    """Payload for a single FCM push delivery."""

    token: str
    title: str
    body: str
    data: dict[str, str]


@dataclass(frozen=True)
class FCMDeliveryResult:
    """Outcome of an FCM push attempt."""

    success: bool
    skipped: bool = False
    provider_message_id: str = ""
    error_message: str = ""
    deactivate_token: bool = False


class BaseFCMAdapter(Protocol):
    """Protocol for FCM delivery adapters."""

    def send(self, message: FCMMessage) -> FCMDeliveryResult:
        """Send a push notification to a single device token."""
        ...


class NoopFCMAdapter:
    """Fallback adapter used when FCM is disabled or unconfigured."""

    def send(self, message: FCMMessage) -> FCMDeliveryResult:
        return FCMDeliveryResult(
            success=False,
            skipped=True,
            error_message="FCM yapılandırılmamış veya devre dışı.",
        )


class HTTPFCMAdapter:
    """HTTP-based FCM adapter reading configuration from Django settings."""

    def __init__(
        self,
        *,
        server_key: str,
        endpoint: str = "https://fcm.googleapis.com/fcm/send",
        timeout_seconds: int = 5,
    ) -> None:
        self.server_key = server_key
        self.endpoint = endpoint
        self.timeout_seconds = timeout_seconds

    def send(self, message: FCMMessage) -> FCMDeliveryResult:
        if not self.server_key:
            return FCMDeliveryResult(
                success=False,
                skipped=True,
                error_message="FCM sunucu anahtarı tanımlı değil.",
            )

        payload = json.dumps(
            {
                "to": message.token,
                "notification": {
                    "title": message.title,
                    "body": message.body,
                },
                "data": message.data,
            }
        ).encode("utf-8")

        req = urllib.request.Request(
            self.endpoint,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"key={self.server_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw_body = resp.read().decode("utf-8", errors="replace")
                parsed = json.loads(raw_body) if raw_body else {}
        except urllib.error.HTTPError as exc:
            return FCMDeliveryResult(
                success=False,
                error_message=f"FCM HTTP {exc.code}",
            )
        except Exception as exc:  # pragma: no cover - defensive network guard
            return FCMDeliveryResult(
                success=False,
                error_message=f"FCM bağlantı hatası: {type(exc).__name__}",
            )

        if parsed.get("failure", 0) > 0:
            results = parsed.get("results") or []
            err_code = results[0].get("error", "UnknownError") if results else "UnknownError"
            return FCMDeliveryResult(
                success=False,
                error_message=f"FCM hatası: {err_code}",
                deactivate_token=err_code in ("NotRegistered", "InvalidRegistration"),
            )

        results = parsed.get("results") or []
        msg_id = ""
        if results and isinstance(results[0], dict):
            msg_id = str(results[0].get("message_id", ""))
        return FCMDeliveryResult(success=True, provider_message_id=msg_id)


def get_fcm_adapter() -> BaseFCMAdapter:
    """Resolve the active FCM adapter from Django settings."""
    adapter_path = getattr(settings, "FCM_ADAPTER", "")
    if adapter_path:
        adapter_cls = import_string(adapter_path)
        return adapter_cls()

    fcm_enabled = bool(getattr(settings, "FCM_ENABLED", False))
    server_key = str(getattr(settings, "FCM_SERVER_KEY", "") or "").strip()
    if not fcm_enabled or not server_key:
        return NoopFCMAdapter()

    endpoint = str(
        getattr(settings, "FCM_ENDPOINT", "https://fcm.googleapis.com/fcm/send")
    )
    return HTTPFCMAdapter(server_key=server_key, endpoint=endpoint)
