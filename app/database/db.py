"""SQLite persistence for the cold-chain pipeline.

A single small module owns the schema and every write used by the pipeline,
so the consumer, alert service and dashboard never talk SQL to each other
directly. Connections use WAL mode so the dashboard can read while the
consumer writes.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator

from app.common import fleet
from app.common.config import get_settings
from app.common.schema import SensorEvent
from app.common.timeutil import fmt_ts, now_iso, now_utc, parse_ts

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: str | Path | None = None) -> sqlite3.Connection:
    path = Path(db_path) if db_path else get_settings().db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA busy_timeout=15000")
    return conn


@contextmanager
def session(db_path: str | Path | None = None) -> Iterator[sqlite3.Connection]:
    conn = connect(db_path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path | None = None, seed: bool = True, retries: int = 15) -> Path:
    """Create the schema (idempotent) and seed the simulated fleet.

    Retries when another pipeline process holds the SQLite write lock -
    starting components while the stream consumer is live is normal.
    """
    import time

    path = Path(db_path) if db_path else get_settings().db_path
    for attempt in range(retries):
        try:
            with session(path) as conn:
                conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
                if seed:
                    seed_fleet(conn)
            return path
        except sqlite3.OperationalError as exc:
            if "locked" not in str(exc).lower() or attempt == retries - 1:
                raise
            time.sleep(4)
    return path


def seed_fleet(conn: sqlite3.Connection) -> None:
    for b in fleet.BRANCHES:
        conn.execute(
            "INSERT OR IGNORE INTO branches(branch_id, branch_name, city) VALUES (?,?,?)",
            (b.branch_id, b.branch_name, b.city),
        )
    for r in fleet.STORAGE_ROOMS:
        conn.execute(
            "INSERT OR IGNORE INTO storage_rooms(storage_room_id, branch_id, room_name, target_min_c, target_max_c, capacity_litres)"
            " VALUES (?,?,?,?,?,?)",
            (r.storage_room_id, r.branch_id, r.room_name, r.target_min_c, r.target_max_c, r.capacity_litres),
        )
    installed = fmt_ts(now_utc())
    for s in fleet.SENSORS:
        conn.execute(
            "INSERT OR IGNORE INTO sensors(sensor_id, storage_room_id, sensor_type, installed_at) VALUES (?,?,?,?)",
            (s.sensor_id, s.storage_room_id, s.sensor_type, installed),
        )


# ---------------------------------------------------------------------------
# Event persistence
# ---------------------------------------------------------------------------

def insert_raw_event(conn: sqlite3.Connection, ev: SensorEvent, *, received_time: str,
                     partition: int | None, offset: int | None,
                     storage_room_id: str, branch_id: str) -> bool:
    """Insert a raw event. Returns False when the event_id was already stored."""
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO raw_events(
            event_id, sensor_id, storage_room_id, branch_id, event_time, ingestion_time,
            received_time, temperature_celsius, humidity_percentage, event_type,
            is_simulated, mode, kafka_partition, kafka_offset, payload)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (
            ev.event_id, ev.sensor_id, storage_room_id, branch_id, ev.event_time,
            ev.ingestion_time, received_time, ev.temperature_celsius,
            ev.humidity_percentage, ev.event_type, int(ev.is_simulated), ev.mode,
            partition, offset, json.dumps(ev.raw, ensure_ascii=False),
        ),
    )
    return cur.rowcount == 1


def record_duplicate(conn: sqlite3.Connection, event_id: str, *, partition: int | None, offset: int | None) -> None:
    conn.execute(
        "INSERT OR IGNORE INTO duplicate_events(event_id, seen_at, kafka_partition, kafka_offset) VALUES (?,?,?,?)",
        (event_id, now_iso(), partition, offset),
    )


def record_rejected(conn: sqlite3.Connection, error: str, raw_payload: str) -> None:
    conn.execute(
        "INSERT INTO rejected_events(received_time, error, raw_payload) VALUES (?,?,?)",
        (now_iso(), error, raw_payload),
    )


def record_processing_error(conn: sqlite3.Connection, component: str, message: str, detail: str | None = None) -> None:
    conn.execute(
        "INSERT INTO processing_errors(ts, component, message, detail) VALUES (?,?,?,?)",
        (now_iso(), component, message, detail),
    )


# ---------------------------------------------------------------------------
# Window aggregates
# ---------------------------------------------------------------------------

def upsert_window(conn: sqlite3.Connection, *, window_id: str, sensor_id: str, storage_room_id: str,
                  window_start: str, window_end: str, avg_temp: float, min_temp: float,
                  max_temp: float, readings: int, late_events: int) -> bool:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO window_aggregates(
            window_id, sensor_id, storage_room_id, window_start, window_end,
            avg_temperature, min_temperature, max_temperature, readings, late_events, emitted_at)
        VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """,
        (window_id, sensor_id, storage_room_id, window_start, window_end,
         avg_temp, min_temp, max_temp, readings, late_events, now_iso()),
    )
    return cur.rowcount == 1


def record_late_event(conn: sqlite3.Connection, *, event_id: str, sensor_id: str, event_time: str,
                      window_start: str, reason: str) -> bool:
    cur = conn.execute(
        "INSERT OR IGNORE INTO late_events(event_id, sensor_id, event_time, arrived_at, window_start, reason)"
        " VALUES (?,?,?,?,?,?)",
        (event_id, sensor_id, event_time, now_iso(), window_start, reason),
    )
    return cur.rowcount == 1


# ---------------------------------------------------------------------------
# Incidents
# ---------------------------------------------------------------------------

def create_incident(conn: sqlite3.Connection, *, incident_id: str, storage_room_id: str, sensor_id: str,
                    started_at: str, peak_temperature: float) -> None:
    conn.execute(
        """
        INSERT INTO incidents(incident_id, storage_room_id, sensor_id, started_at, last_breach_at,
                              peak_temperature, status)
        VALUES (?,?,?,?,?,?, 'OPEN')
        ON CONFLICT(storage_room_id, started_at) DO NOTHING
        """,
        (incident_id, storage_room_id, sensor_id, started_at, started_at, peak_temperature),
    )


def update_incident_progress(conn: sqlite3.Connection, incident_id: str, *, last_breach_at: str,
                             peak_temperature: float) -> None:
    conn.execute(
        """
        UPDATE incidents
           SET last_breach_at = MAX(last_breach_at, ?),
               peak_temperature = MAX(peak_temperature, ?)
         WHERE incident_id = ?
        """,
        (last_breach_at, peak_temperature, incident_id),
    )


def confirm_incident(conn: sqlite3.Connection, incident_id: str, *, confirmed_at: str, breach_seconds: float) -> None:
    conn.execute(
        "UPDATE incidents SET status='CONFIRMED', confirmed_at=?, breach_seconds=? WHERE incident_id=? AND status='OPEN'",
        (confirmed_at, breach_seconds, incident_id),
    )


def resolve_incident(conn: sqlite3.Connection, incident_id: str, *, resolved_at: str,
                     breach_seconds: float, reason: str) -> None:
    conn.execute(
        """
        UPDATE incidents
           SET status='RESOLVED', resolved_at=?, breach_seconds=?, resolution_reason=?
         WHERE incident_id=? AND status != 'RESOLVED'
        """,
        (resolved_at, breach_seconds, reason, incident_id),
    )


def get_incident(conn: sqlite3.Connection, incident_id: str) -> sqlite3.Row | None:
    return conn.execute("SELECT * FROM incidents WHERE incident_id=?", (incident_id,)).fetchone()


def get_open_incident(conn: sqlite3.Connection, storage_room_id: str) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM incidents WHERE storage_room_id=? AND status != 'RESOLVED' ORDER BY started_at DESC LIMIT 1",
        (storage_room_id,),
    ).fetchone()


# ---------------------------------------------------------------------------
# Notifications
# ---------------------------------------------------------------------------

def insert_notification(conn: sqlite3.Connection, *, notification_id: str, incident_id: str, channel: str,
                        status: str, provider: str, recipient: str | None, message: str,
                        api_status: str | None, response: str | None, error: str | None,
                        attempt_no: int = 1) -> bool:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO notifications(notification_id, incident_id, channel, status, provider,
            recipient, message, api_status, response, attempted_at, completed_at, error, attempt_no)
        VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
        """,
        (notification_id, incident_id, channel, status, provider, recipient, message,
         api_status, response, now_iso(), now_iso(), error, attempt_no),
    )
    return cur.rowcount == 1


def notification_exists(conn: sqlite3.Connection, incident_id: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM notifications WHERE incident_id=? AND status IN ('SENT','SIMULATED') LIMIT 1",
        (incident_id,),
    ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# Latency
# ---------------------------------------------------------------------------

def record_latency(conn: sqlite3.Connection, *, event_id: str, event_time: str, ingestion_time: str,
                   processing_time: str, db_write_time: str, mode: str) -> None:
    pipeline_ms = (parse_ts(db_write_time) - parse_ts(event_time)).total_seconds() * 1000.0
    conn.execute(
        """
        INSERT OR IGNORE INTO latency_measurements(
            event_id, event_time, ingestion_time, processing_time, db_write_time, mode, pipeline_latency_ms)
        VALUES (?,?,?,?,?,?,?)
        """,
        (event_id, event_time, ingestion_time, processing_time, db_write_time, mode, pipeline_ms),
    )


def observe_visible_events(conn: sqlite3.Connection) -> int:
    """Mark unobserved latency rows as visible 'now' - called on every dashboard refresh.

    This is how dashboard availability is instrumented: an event is considered
    available on the dashboard at the first refresh that can see its row.
    """
    observed_at = now_iso()
    cur = conn.execute(
        """
        UPDATE latency_measurements
           SET dashboard_observed_at = ?,
               e2e_latency_ms = (julianday(?) - julianday(event_time)) * 86400000.0
         WHERE dashboard_observed_at IS NULL
        """,
        (observed_at, observed_at),
    )
    conn.execute(
        "INSERT INTO dashboard_refreshes(refreshed_at, events_observed) VALUES (?,?)",
        (observed_at, max(cur.rowcount, 0)),
    )
    return cur.rowcount


# ---------------------------------------------------------------------------
# Health / offsets
# ---------------------------------------------------------------------------

def heartbeat(conn: sqlite3.Connection, service: str, status: str, detail: str = "", pid: int | None = None) -> None:
    conn.execute(
        """
        INSERT INTO service_heartbeats(service, status, detail, pid, updated_at)
        VALUES (?,?,?,?,?)
        ON CONFLICT(service) DO UPDATE SET status=excluded.status, detail=excluded.detail,
            pid=excluded.pid, updated_at=excluded.updated_at
        """,
        (service, status, detail, pid, now_iso()),
    )


def log_consumer_offset(conn: sqlite3.Connection, group_id: str, topic: str, partition: int,
                        offset: int, note: str = "") -> None:
    conn.execute(
        "INSERT INTO consumer_offsets_log(group_id, topic, partition, offset, logged_at, note) VALUES (?,?,?,?,?,?)",
        (group_id, topic, partition, offset, now_iso(), note),
    )


def mark_restored_events(conn: sqlite3.Connection, event_ids: Iterable[str]) -> None:
    """No-op hook kept for clarity: restored events are already in raw_events."""
    return None


# ---------------------------------------------------------------------------
# Operator acknowledgements (human-in-the-loop)
# ---------------------------------------------------------------------------

def acknowledge_incident(conn: sqlite3.Connection, incident_id: str,
                         acknowledged_by: str = "operator", note: str = "") -> bool:
    """Record the first acknowledgement of an incident. Returns True if newly recorded."""
    cur = conn.execute(
        "INSERT OR IGNORE INTO alert_acknowledgements "
        "(incident_id, acknowledged_at, acknowledged_by, note) VALUES (?, ?, ?, ?)",
        (incident_id, now_iso(), acknowledged_by, note),
    )
    return cur.rowcount == 1


def acknowledgements(conn: sqlite3.Connection) -> dict[str, str]:
    """incident_id -> acknowledged_at."""
    return {row[0]: row[1] for row in
            conn.execute("SELECT incident_id, acknowledged_at FROM alert_acknowledgements")}
