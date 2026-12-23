"""Notification service: Africa's Talking SMS with a labelled simulation fallback.

Honesty rules implemented here:

* ``SENT``       - the Africa's Talking API accepted the request. In the
                   sandbox this only means "request accepted / sandbox
                   simulated", never "delivered to a handset".
* ``SIMULATED``  - no API call was made (missing credentials or recipient);
                   the message is only written locally and clearly labelled.
* ``FAILED``     - an API call was attempted and failed; the error is stored.

The API key is read from configuration and is never logged or persisted in
the database.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any

import requests

from app.database import db
from app.common.config import Settings, get_settings
from app.common.logging_setup import setup_logging
from app.common.timeutil import now_iso
from app.alerts import templates


@dataclass
class SMSResult:
    status: str            # SENT | SIMULATED | FAILED
    provider: str
    api_status: str | None = None
    response: str | None = None
    error: str | None = None
    recipient: str | None = None


class SMSProvider:
    name = "base"

    def send(self, to: str | None, message: str) -> SMSResult:  # pragma: no cover - interface
        raise NotImplementedError


class SimulatedSMSProvider(SMSProvider):
    """Local simulation used when the sandbox cannot be called."""

    name = "simulation"

    def __init__(self, reason: str):
        self.reason = reason

    def send(self, to: str | None, message: str) -> SMSResult:
        return SMSResult(
            status="SIMULATED",
            provider=self.name,
            api_status="not_sent",
            response=f"Local simulation only - no Africa's Talking API call was made ({self.reason}).",
            recipient=to,
        )


class AfricaTalkingSMSProvider(SMSProvider):
    name = "africastalking-sandbox"

    def __init__(self, *, username: str, api_key: str, sender_id: str = "",
                 base_url: str = "https://api.sandbox.africastalking.com",
                 timeout: float = 10.0, max_retries: int = 1, backoff: float = 1.0,
                 session: requests.Session | None = None):
        if not api_key:
            raise ValueError("Africa's Talking API key is required")
        self.username = username
        self._api_key = api_key
        self.sender_id = sender_id
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self.backoff = backoff
        self._session = session or requests.Session()
        self._logger = setup_logging("sms", console=False)

    def _sanitise(self, data: Any) -> str:
        text = json.dumps(data, ensure_ascii=False) if not isinstance(data, str) else data
        # Never store or log the API key even if an error echoes headers.
        return text.replace(self._api_key, "***")[:2000]

    def send(self, to: str | None, message: str) -> SMSResult:
        if not to:
            return SMSResult(status="SIMULATED", provider=self.name, api_status="no_recipient",
                             response="No recipient phone number configured.", recipient=None)
        url = f"{self.base_url}/version1/messaging"
        headers = {"apiKey": self._api_key, "Accept": "application/json"}
        payload = {"username": self.username, "to": to, "message": message}
        if self.sender_id:
            payload["from"] = self.sender_id

        last_error = None
        api_status = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._session.post(url, headers=headers, data=payload, timeout=self.timeout)
                api_status = str(resp.status_code)
                body = self._sanitise(resp.text)
                if resp.status_code in (200, 201):
                    self._logger.info("SMS accepted by Africa's Talking sandbox (status %s)", resp.status_code)
                    return SMSResult(status="SENT", provider=self.name, api_status=api_status,
                                     response=body, recipient=to)
                if resp.status_code >= 500 and attempt < self.max_retries:
                    last_error = f"HTTP {resp.status_code}"
                    time.sleep(self.backoff * (attempt + 1))
                    continue
                self._logger.warning("SMS API rejected the request: HTTP %s", resp.status_code)
                return SMSResult(status="FAILED", provider=self.name, api_status=api_status,
                                 response=body, error=f"HTTP {resp.status_code}", recipient=to)
            except requests.RequestException as exc:
                last_error = f"{type(exc).__name__}: {exc}"
                if attempt < self.max_retries:
                    time.sleep(self.backoff * (attempt + 1))
                    continue
        self._logger.error("SMS API request failed after retries: %s", last_error)
        return SMSResult(status="FAILED", provider=self.name, api_status=api_status,
                         error=last_error, recipient=to)


def build_provider(settings: Settings | None = None, *, force_simulation: bool = False) -> SMSProvider:
    settings = settings or get_settings()
    if force_simulation:
        return SimulatedSMSProvider("simulation requested")
    if not settings.sms_enabled:
        return SimulatedSMSProvider("SMS disabled by configuration (SMS_ENABLED=false)")
    if not settings.at_api_key or not settings.at_username:
        return SimulatedSMSProvider("Africa's Talking credentials not configured")
    if not settings.at_recipient_phone:
        return SimulatedSMSProvider("AT_RECIPIENT_PHONE not configured")
    return AfricaTalkingSMSProvider(
        username=settings.at_username,
        api_key=settings.at_api_key,
        sender_id=settings.at_sender_id,
        base_url=settings.at_base_url,
        max_retries=settings.sms_max_retries,
    )


class NotificationService:
    """Formats, sends and records SMS notifications for breach incidents."""

    def __init__(self, settings: Settings | None = None, provider: SMSProvider | None = None):
        self.settings = settings or get_settings()
        self.provider = provider if provider is not None else build_provider(self.settings)
        self.logger = setup_logging("notifier", console=False)

    def notify_incident(self, conn, incident) -> dict:
        """Send one SMS for a confirmed incident; never twice for the same incident."""
        incident_id = incident["incident_id"]
        if db.notification_exists(conn, incident_id):
            return {"status": "SKIPPED", "reason": "notification already recorded for this incident"}

        room = conn.execute(
            "SELECT r.room_name, r.storage_room_id, b.branch_name FROM storage_rooms r "
            "JOIN branches b ON b.branch_id = r.branch_id WHERE r.storage_room_id=?",
            (incident["storage_room_id"],),
        ).fetchone()
        room_name = room["room_name"] if room else incident["storage_room_id"]
        branch_name = room["branch_name"] if room else ""

        message = templates.breach_sms(
            room_name=room_name,
            storage_room_id=incident["storage_room_id"],
            branch_name=branch_name,
            peak_temperature=float(incident["peak_temperature"]),
            threshold=self.settings.temperature_threshold_c,
            started_at=incident["started_at"],
            incident_id=incident_id,
        )
        result = self.provider.send(self.settings.at_recipient_phone or None, message)

        inserted = db.insert_notification(
            conn,
            notification_id=f"{incident_id}-sms-1",
            incident_id=incident_id,
            channel="sms",
            status=result.status,
            provider=result.provider,
            recipient=result.recipient,
            message=message,
            api_status=result.api_status,
            response=result.response,
            error=result.error,
            attempt_no=1,
        )
        self.logger.info("Notification for %s: %s (%s)", incident_id, result.status, result.provider)
        return {
            "status": result.status,
            "provider": result.provider,
            "api_status": result.api_status,
            "inserted": inserted,
            "recipient": result.recipient,
            "attempted_at": now_iso(),
        }

