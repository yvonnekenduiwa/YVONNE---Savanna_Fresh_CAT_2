"""Unit tests for the SMS notification service (no real network calls)."""
import json
from datetime import datetime, timedelta, timezone

import pytest
import requests

from app.alerts.notifier import (
    AfricaTalkingSMSProvider,
    NotificationService,
    SimulatedSMSProvider,
    build_provider,
)
from app.common.config import Settings
from app.database import db


class FakeResponse:
    def __init__(self, status_code=201, text='{"SMSMessageData": {"Message": "Sent to 1/1"}}'):
        self.status_code = status_code
        self.text = text


class FakeSession:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def post(self, url, headers=None, data=None, timeout=None):
        self.calls.append({"url": url, "headers": headers, "data": data, "timeout": timeout})
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def settings(**overrides) -> Settings:
    base = dict(at_username="sandbox", at_api_key="test-key-123", at_recipient_phone="+254700000001",
                at_base_url="https://api.sandbox.africastalking.com", sms_enabled=True, sms_max_retries=2)
    base.update(overrides)
    return Settings(**base)


def test_provider_selection_simulation_without_credentials():
    p = build_provider(Settings(at_api_key="", at_recipient_phone=""))
    assert isinstance(p, SimulatedSMSProvider)


def test_provider_selection_simulation_without_recipient():
    p = build_provider(Settings(at_api_key="k", at_recipient_phone=""))
    assert isinstance(p, SimulatedSMSProvider)


def test_provider_selection_real_sandbox_when_configured():
    p = build_provider(settings())
    assert isinstance(p, AfricaTalkingSMSProvider)


def test_api_request_construction_and_success():
    session = FakeSession([FakeResponse(201)])
    provider = AfricaTalkingSMSProvider(username="sandbox", api_key="test-key-123",
                                       base_url="https://api.sandbox.africastalking.com",
                                       session=session)
    result = provider.send("+254700000001", "hello")
    assert result.status == "SENT"
    assert result.api_status == "201"
    call = session.calls[0]
    assert call["url"] == "https://api.sandbox.africastalking.com/version1/messaging"
    assert call["headers"]["apiKey"] == "test-key-123"
    assert call["data"] == {"username": "sandbox", "to": "+254700000001", "message": "hello"}


def test_api_failure_is_recorded():
    session = FakeSession([FakeResponse(401, '{"error": "invalid api key"}')])
    provider = AfricaTalkingSMSProvider(username="sandbox", api_key="test-key-123", session=session)
    result = provider.send("+254700000001", "hello")
    assert result.status == "FAILED"
    assert result.api_status == "401"


def test_network_error_retried_then_failed():
    session = FakeSession([requests.ConnectionError("boom"), requests.ConnectionError("boom"),
                           requests.ConnectionError("boom")])
    provider = AfricaTalkingSMSProvider(username="sandbox", api_key="k", session=session,
                                        max_retries=2, backoff=0)
    result = provider.send("+254700000001", "hello")
    assert result.status == "FAILED"
    assert len(session.calls) == 3
    assert "ConnectionError" in (result.error or "")


def test_no_credential_leak_in_response():
    session = FakeSession([FakeResponse(400, "bad key test-key-123 rejected")])
    provider = AfricaTalkingSMSProvider(username="sandbox", api_key="test-key-123", session=session)
    result = provider.send("+254700000001", "hello")
    assert "test-key-123" not in (result.response or "")


def test_notify_incident_records_notification_and_prevents_duplicates(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    svc = NotificationService(settings(at_recipient_phone=""), provider=SimulatedSMSProvider("test"))
    with db.session(path) as conn:
        conn.execute(
            "INSERT INTO incidents(incident_id, storage_room_id, sensor_id, started_at, last_breach_at,"
            " peak_temperature, status) VALUES ('INC-1','ROOM-NKR-01','CR-M118',?,?,9.0,'CONFIRMED')",
            (db.now_iso(), db.now_iso()),
        )
        incident = db.get_incident(conn, "INC-1")
        first = svc.notify_incident(conn, incident)
        assert first["status"] == "SIMULATED"
        second = svc.notify_incident(conn, incident)
        assert second["status"] == "SKIPPED"
        rows = conn.execute("SELECT status, provider FROM notifications").fetchall()
        assert len(rows) == 1


def test_message_contains_room_and_incident(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    svc = NotificationService(settings(), provider=SimulatedSMSProvider("test"))
    with db.session(path) as conn:
        conn.execute(
            "INSERT INTO incidents(incident_id, storage_room_id, sensor_id, started_at, last_breach_at,"
            " peak_temperature, status) VALUES ('INC-9','ROOM-NKR-01','CR-M118',?,?,10.5,'CONFIRMED')",
            (db.now_iso(), db.now_iso()),
        )
        svc.notify_incident(conn, db.get_incident(conn, "INC-9"))
        message = conn.execute("SELECT message FROM notifications").fetchone()[0]
        assert "ROOM-NKR-01" in message
        assert "INC-9" in message
        assert "10.5" in message
