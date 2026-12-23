"""Pipeline tests: records in -> database rows, windows, incidents, notifications out."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from app.alerts.notifier import NotificationService, SimulatedSMSProvider
from app.common.config import Settings
from app.database import db
from app.processing.pipeline import StreamProcessor

BASE = datetime(2026, 1, 1, 8, 0, 0, tzinfo=timezone.utc)


class MemorySink:
    def __init__(self):
        self.messages = []

    def send(self, topic, key, value):
        self.messages.append((topic, key, value))


@pytest.fixture()
def env(tmp_path):
    path = tmp_path / "pipe.db"
    db.init_db(path)
    conn = db.connect(path)
    settings = Settings(db_path=path, at_api_key="", at_recipient_phone="", sms_enabled=False)
    sink = MemorySink()
    notifier = NotificationService(settings, provider=SimulatedSMSProvider("unit test"))
    proc = StreamProcessor(conn=conn, settings=settings, sink=sink, notifier=notifier)
    yield proc, conn, sink
    conn.close()


def event(seconds: int, temp: float, *, sensor="CR-M118", event_id=None, extra=None):
    payload = {
        "event_id": event_id or f"evt-{sensor}-{seconds}-{temp}",
        "event_time": (BASE + timedelta(seconds=seconds)).isoformat(),
        "ingestion_time": datetime.now(timezone.utc).isoformat(),
        "sensor_id": sensor,
        "temperature_celsius": temp,
        "humidity_percentage": 50.0,
        "event_type": "NORMAL",
        "is_simulated": True,
    }
    if extra:
        payload.update(extra)
    return json.dumps(payload)


def feed(proc, raw, partition=0, offset=0):
    return proc.process_record(raw_value=raw.encode(), partition=partition, offset=offset)


def test_normal_event_persisted(env):
    proc, conn, _ = env
    r = feed(proc, event(0, 4.0))
    assert r.kind == "processed"
    row = conn.execute("SELECT sensor_id, storage_room_id, branch_id FROM raw_events").fetchone()
    assert tuple(row) == ("CR-M118", "ROOM-NKR-01", "BR-NKR")


def test_duplicate_event_not_counted_twice(env):
    proc, conn, _ = env
    raw = event(0, 4.0, event_id="same-id")
    assert feed(proc, raw).kind == "processed"
    assert feed(proc, raw, offset=1).kind == "duplicate"
    assert conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0] == 1
    assert conn.execute("SELECT COUNT(*) FROM duplicate_events").fetchone()[0] == 1


def test_invalid_event_rejected(env):
    proc, conn, _ = env
    r = feed(proc, json.dumps({"event_id": "x", "event_time": BASE.isoformat()}))
    assert r.kind == "rejected"
    assert conn.execute("SELECT COUNT(*) FROM rejected_events").fetchone()[0] == 1
    # malformed JSON too
    assert feed(proc, "not json {").kind == "rejected"
    assert conn.execute("SELECT COUNT(*) FROM rejected_events").fetchone()[0] == 2


def test_window_emitted_after_watermark_advances(env):
    proc, conn, sink = env
    feed(proc, event(10, 4.0))
    feed(proc, event(20, 6.0))
    feed(proc, event(30, 5.0))
    assert conn.execute("SELECT COUNT(*) FROM window_aggregates").fetchone()[0] == 0
    feed(proc, event(430, 3.0))  # watermark 310 > window end 300
    rows = conn.execute("SELECT * FROM window_aggregates").fetchall()
    assert len(rows) == 1
    row = rows[0]
    assert row["readings"] == 3
    assert row["avg_temperature"] == pytest.approx(5.0)
    assert row["min_temperature"] == 4.0
    assert row["max_temperature"] == 6.0
    processed = [m for m in sink.messages if m[0] == "cold-chain-processed-events"]
    assert processed and processed[0][2]["type"] == "window_aggregate"


def test_late_event_recorded_not_restated(env):
    proc, conn, _ = env
    feed(proc, event(10, 4.0))
    feed(proc, event(430, 3.0))  # closes [0,300)
    before = conn.execute("SELECT avg_temperature, readings FROM window_aggregates").fetchone()
    r = feed(proc, event(20, 20.0))
    assert r.kind == "late"
    after = conn.execute("SELECT avg_temperature, readings, late_events FROM window_aggregates").fetchone()
    assert after["avg_temperature"] == before["avg_temperature"]
    assert after["readings"] == before["readings"]
    assert after["late_events"] == 1
    assert conn.execute("SELECT COUNT(*) FROM late_events").fetchone()[0] == 1


def test_breach_confirmed_after_five_minutes_and_notified_once(env):
    proc, conn, sink = env
    for t in (0, 60, 120, 180, 240, 300):
        feed(proc, event(t, 9.0 + t / 1000.0))
    inc = conn.execute("SELECT status, confirmed_at FROM incidents").fetchone()
    assert inc is not None and inc["status"] == "CONFIRMED"
    assert conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 1
    alerts = [m for m in sink.messages if m[0] == "cold-chain-alerts" and m[2]["type"] == "breach_alert"]
    assert len(alerts) == 1

    # continuing breach must not notify again
    feed(proc, event(360, 9.5))
    assert conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 1


def test_short_breach_no_alert(env):
    proc, conn, _ = env
    feed(proc, event(0, 9.0))
    feed(proc, event(60, 9.2))
    feed(proc, event(120, 5.0))
    inc = conn.execute("SELECT status, resolved_at FROM incidents").fetchone()
    assert inc["status"] == "RESOLVED"
    assert conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0] == 0


def test_recovery_after_confirmed_breach(env):
    proc, conn, sink = env
    for t in (0, 60, 120, 180, 240, 300):
        feed(proc, event(t, 9.0))
    feed(proc, event(360, 9.4))
    feed(proc, event(400, 5.0))
    inc = conn.execute("SELECT status, resolved_at, resolution_reason FROM incidents").fetchone()
    assert inc["status"] == "RESOLVED"
    assert inc["resolved_at"] is not None
    resolved = [m for m in sink.messages if m[0] == "cold-chain-alerts" and m[2]["type"] == "breach_resolved"]
    assert len(resolved) == 1
    assert resolved[0][2]["was_confirmed"] is True


def test_incident_does_not_duplicate_across_restore(env, tmp_path):
    """A restarted processor sees the open incident and does not open a second one."""
    proc, conn, _ = env
    feed(proc, event(0, 9.0))
    feed(proc, event(60, 9.2))
    # new processor on the same connection state (simulates restart)
    proc2 = StreamProcessor(conn=conn, settings=proc.settings, sink=proc.sink, notifier=proc.notifier)
    feed(proc2, event(120, 9.4))
    count = conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0]
    assert count == 1
