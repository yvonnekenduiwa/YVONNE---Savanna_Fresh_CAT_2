"""Unit tests for the SQLite persistence layer."""
from datetime import datetime, timedelta, timezone

from app.common.schema import validate_event
from app.database import db

NOW = datetime.now(timezone.utc)


def make_event(event_id="evt-1", seconds_ago=10, temp=4.0):
    p = {
        "event_id": event_id,
        "event_time": (NOW - timedelta(seconds=seconds_ago)).isoformat(),
        "ingestion_time": NOW.isoformat(),
        "sensor_id": "CR-M118",
        "storage_room_id": "ROOM-NKR-01",
        "branch_id": "BR-NKR",
        "temperature_celsius": temp,
        "humidity_percentage": 50.0,
        "event_type": "NORMAL",
        "is_simulated": True,
    }
    return validate_event(p)


def test_init_creates_schema_and_seeds_fleet(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    with db.session(path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM branches").fetchone()[0] == 3
        assert conn.execute("SELECT COUNT(*) FROM storage_rooms").fetchone()[0] == 4
        assert conn.execute("SELECT COUNT(*) FROM sensors").fetchone()[0] == 6
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"raw_events", "window_aggregates", "incidents", "notifications",
                "latency_measurements", "late_events", "rejected_events"} <= tables


def test_insert_raw_event_deduplicates(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    ev = make_event()
    with db.session(path) as conn:
        assert db.insert_raw_event(conn, ev, received_time=db.now_iso(), partition=0, offset=1,
                                   storage_room_id="ROOM-NKR-01", branch_id="BR-NKR") is True
        assert db.insert_raw_event(conn, ev, received_time=db.now_iso(), partition=0, offset=2,
                                   storage_room_id="ROOM-NKR-01", branch_id="BR-NKR") is False
        assert conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0] == 1


def test_window_unique_per_sensor_and_start(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    with db.session(path) as conn:
        kwargs = dict(sensor_id="CR-M118", storage_room_id="ROOM-NKR-01",
                      window_start="2026-01-01T08:00:00.000000Z", window_end="2026-01-01T08:05:00.000000Z",
                      avg_temp=4.0, min_temp=3.0, max_temp=5.0, readings=3, late_events=0)
        assert db.upsert_window(conn, window_id="w1", **kwargs) is True
        assert db.upsert_window(conn, window_id="w1-again", **kwargs) is False
        assert conn.execute("SELECT COUNT(*) FROM window_aggregates").fetchone()[0] == 1


def test_notification_unique_per_incident_attempt(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    with db.session(path) as conn:
        conn.execute(
            "INSERT INTO incidents(incident_id, storage_room_id, sensor_id, started_at, last_breach_at,"
            " peak_temperature, status) VALUES ('INC-1','ROOM-NKR-01','CR-M118',?,? ,9.0,'CONFIRMED')",
            (db.now_iso(), db.now_iso()),
        )
        kwargs = dict(incident_id="INC-1", channel="sms", status="SIMULATED", provider="simulation",
                      recipient=None, message="m", api_status=None, response=None, error=None)
        assert db.insert_notification(conn, notification_id="n1", **kwargs) is True
        assert db.insert_notification(conn, notification_id="n2", **kwargs) is False


def test_observe_visible_events_computes_e2e_latency(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    with db.session(path) as conn:
        ev = make_event(seconds_ago=30)
        db.record_latency(conn, event_id=ev.event_id, event_time=ev.event_time,
                          ingestion_time=ev.ingestion_time, processing_time=db.now_iso(),
                          db_write_time=db.now_iso(), mode="live")
        n = db.observe_visible_events(conn)
        assert n == 1
        row = conn.execute("SELECT dashboard_observed_at, e2e_latency_ms FROM latency_measurements").fetchone()
        assert row["dashboard_observed_at"] is not None
        # NOW is fixed at import time, so on a slow machine the event can
        # legitimately be older than 30 s by now: derive the upper bound from
        # the real clock instead of hard-coding it.
        elapsed_ms = (datetime.now(timezone.utc) - (NOW - timedelta(seconds=30))).total_seconds() * 1000
        assert 29_000 < row["e2e_latency_ms"] < elapsed_ms + 5_000
        # nothing left to observe on a second refresh
        assert db.observe_visible_events(conn) == 0


def test_heartbeat_upsert(tmp_path):
    path = tmp_path / "t.db"
    db.init_db(path)
    with db.session(path) as conn:
        db.heartbeat(conn, "consumer", "RUNNING", "x", pid=1)
        db.heartbeat(conn, "consumer", "STOPPED", "y", pid=2)
        rows = conn.execute("SELECT status, detail, pid FROM service_heartbeats").fetchall()
        assert len(rows) == 1
        assert tuple(rows[0]) == ("STOPPED", "y", 2)
