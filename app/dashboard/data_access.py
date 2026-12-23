"""Read-side queries used by the Streamlit dashboard.

Everything here reads the real SQLite database - there is no static demo
data. Functions tolerate an empty database and a missing broker.
"""
from __future__ import annotations

import sqlite3
from datetime import timedelta

import pandas as pd

from app.common import stats
from app.common.config import PROJECT_ROOT, get_settings
from app.common.timeutil import fmt_ts, now_iso, now_utc, parse_ts, seconds_between
from app.database import db

# Sensor status thresholds (seconds since the sensor's last reading).
SENSOR_ACTIVE_SECONDS = 60
SENSOR_STALE_SECONDS = 600
# A heartbeat older than this is not trusted as a live status.
HEARTBEAT_STALE_SECONDS = 60


def connect() -> sqlite3.Connection:
    return db.connect()


def display_path(path) -> str:
    """Show project-managed paths relative to the project root (portable display)."""
    from pathlib import Path
    p = Path(path)
    try:
        return str(p.relative_to(PROJECT_ROOT)).replace("\\", "/")
    except ValueError:
        return str(p)


# ---------------------------------------------------------------------------
# Filters
# ---------------------------------------------------------------------------

def filter_options(conn: sqlite3.Connection) -> dict[str, list[str]]:
    branches = [r[0] for r in conn.execute("SELECT branch_id FROM branches ORDER BY branch_id")]
    rooms = [r[0] for r in conn.execute("SELECT storage_room_id FROM storage_rooms ORDER BY storage_room_id")]
    sensors = [r[0] for r in conn.execute("SELECT sensor_id FROM sensors ORDER BY sensor_id")]
    return {"branches": branches, "rooms": rooms, "sensors": sensors}


def _where(branch: str | None, room: str | None, sensor: str | None, column_map: dict[str, str]) -> str:
    clauses = []
    if branch and "branch_id" in column_map:
        clauses.append(f"{column_map['branch_id']} = '{branch}'")
    if room and "storage_room_id" in column_map:
        clauses.append(f"{column_map['storage_room_id']} = '{room}'")
    if sensor and "sensor_id" in column_map:
        clauses.append(f"{column_map['sensor_id']} = '{sensor}'")
    return (" WHERE " + " AND ".join(clauses)) if clauses else ""


# ---------------------------------------------------------------------------
# Service and sensor status
# ---------------------------------------------------------------------------

def service_status(conn: sqlite3.Connection, service: str) -> dict:
    """Effective service status. A stale heartbeat is never reported as running."""
    row = conn.execute("SELECT status, detail, pid, updated_at FROM service_heartbeats WHERE service=?",
                       (service,)).fetchone()
    if row is None:
        return {"service": service, "status": "UNKNOWN", "reported": None, "age_seconds": None,
                "detail": "", "pid": None, "updated_at": None}
    age = seconds_between(row["updated_at"], now_iso())
    reported = row["status"]
    if reported in ("RUNNING", "STARTING") and age > HEARTBEAT_STALE_SECONDS:
        effective = "NO RECENT HEARTBEAT"
    else:
        effective = reported
    return {"service": service, "status": effective, "reported": reported, "age_seconds": age,
            "detail": row["detail"] or "", "pid": row["pid"], "updated_at": row["updated_at"]}


def heartbeats(conn: sqlite3.Connection) -> dict[str, dict]:
    rows = conn.execute("SELECT service, status, detail, pid, updated_at FROM service_heartbeats").fetchall()
    return {r["service"]: dict(r) for r in rows}


# ---------------------------------------------------------------------------
# A. Operational overview
# ---------------------------------------------------------------------------

def overview(conn: sqlite3.Connection) -> dict:
    rooms = conn.execute("SELECT COUNT(*) FROM storage_rooms").fetchone()[0]
    sensors = conn.execute("SELECT COUNT(*) FROM sensors").fetchone()[0]
    cutoff = fmt_ts(now_utc() - timedelta(seconds=SENSOR_STALE_SECONDS))
    active_sensors = conn.execute(
        "SELECT COUNT(DISTINCT sensor_id) FROM raw_events WHERE event_time >= ?", (cutoff,)
    ).fetchone()[0]
    latest = conn.execute(
        "SELECT event_id, sensor_id, storage_room_id, event_time, ingestion_time, temperature_celsius "
        "FROM raw_events ORDER BY event_time DESC LIMIT 1"
    ).fetchone()
    active_alerts = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='CONFIRMED'").fetchone()[0]
    open_breaches = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='OPEN'").fetchone()[0]
    resolved = conn.execute("SELECT COUNT(*) FROM incidents WHERE status='RESOLVED'").fetchone()[0]
    return {
        "rooms": rooms, "sensors": sensors, "active_sensors": active_sensors,
        "latest_event": dict(latest) if latest else None,
        "active_alerts": active_alerts, "open_breaches": open_breaches, "resolved_alerts": resolved,
    }


def current_room_temperatures(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT r.storage_room_id, r.room_name, b.branch_name, r.target_min_c, r.target_max_c,
               e.temperature_celsius, e.event_time, e.sensor_id
        FROM storage_rooms r
        JOIN branches b ON b.branch_id = r.branch_id
        LEFT JOIN raw_events e ON e.event_time = (
            SELECT MAX(e2.event_time) FROM raw_events e2 WHERE e2.storage_room_id = r.storage_room_id
        ) AND e.storage_room_id = r.storage_room_id
        ORDER BY r.storage_room_id
    """
    df = pd.read_sql_query(query, conn)
    threshold = get_settings().temperature_threshold_c
    df["status"] = df["temperature_celsius"].apply(
        lambda t: "NO DATA" if pd.isna(t) else ("BREACH" if t > threshold else "NORMAL")
    )
    return df.drop_duplicates(subset=["storage_room_id"])


def storage_rooms_overview(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT r.storage_room_id, r.room_name, b.branch_name, b.city,
               r.target_min_c, r.target_max_c, r.capacity_litres,
               (SELECT COUNT(*) FROM sensors s WHERE s.storage_room_id = r.storage_room_id) AS sensors,
               (SELECT COUNT(*) FROM raw_events e WHERE e.storage_room_id = r.storage_room_id) AS readings,
               (SELECT MAX(e.event_time) FROM raw_events e WHERE e.storage_room_id = r.storage_room_id) AS last_event,
               (SELECT e.temperature_celsius FROM raw_events e WHERE e.storage_room_id = r.storage_room_id
                 ORDER BY e.event_time DESC LIMIT 1) AS latest_temp
        FROM storage_rooms r JOIN branches b ON b.branch_id = r.branch_id
        ORDER BY r.storage_room_id
    """
    df = pd.read_sql_query(query, conn)
    threshold = get_settings().temperature_threshold_c
    df["status"] = df["latest_temp"].apply(
        lambda t: "NO DATA" if pd.isna(t) else ("BREACH" if t > threshold else "NORMAL"))
    return df


def sensors_overview(conn: sqlite3.Connection) -> pd.DataFrame:
    query = """
        SELECT s.sensor_id, s.sensor_type, s.storage_room_id, r.room_name, b.branch_name,
               (SELECT COUNT(*) FROM raw_events e WHERE e.sensor_id = s.sensor_id) AS readings,
               (SELECT MAX(e.event_time) FROM raw_events e WHERE e.sensor_id = s.sensor_id) AS last_event
        FROM sensors s
        JOIN storage_rooms r ON r.storage_room_id = s.storage_room_id
        JOIN branches b ON b.branch_id = r.branch_id
        ORDER BY s.sensor_id
    """
    df = pd.read_sql_query(query, conn)
    now = now_utc()

    def status(last):
        if pd.isna(last):
            return "NO DATA"
        age = (now - parse_ts(last)).total_seconds()
        if age < SENSOR_ACTIVE_SECONDS:
            return "ACTIVE"
        if age < SENSOR_STALE_SECONDS:
            return "STALE"
        return "OFFLINE"

    df["status"] = df["last_event"].apply(status)
    df["age_seconds"] = df["last_event"].apply(
        lambda last: None if pd.isna(last) else (now - parse_ts(last)).total_seconds())
    return df


# ---------------------------------------------------------------------------
# B. Temperature monitoring
# ---------------------------------------------------------------------------

def recent_events(conn: sqlite3.Connection, *, branch: str | None = None, room: str | None = None,
                  sensor: str | None = None, limit: int = 50) -> pd.DataFrame:
    where = _where(branch, room, sensor, {"branch_id": "branch_id", "storage_room_id": "storage_room_id",
                                          "sensor_id": "sensor_id"})
    query = ("SELECT event_time, sensor_id, storage_room_id, temperature_celsius, event_type, mode "
             "FROM raw_events" + where + " ORDER BY event_time DESC LIMIT " + str(int(limit)))
    df = pd.read_sql_query(query, conn)
    if not df.empty:
        df["event_time"] = pd.to_datetime(df["event_time"])
    return df


def event_type_breakdown(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT event_type, COUNT(*) AS events FROM raw_events GROUP BY event_type ORDER BY events DESC", conn)


def late_event_log(conn: sqlite3.Connection, limit: int = 20) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT arrived_at, sensor_id, event_time, window_start, reason FROM late_events "
        "ORDER BY id DESC LIMIT ?", conn, params=(limit,))


def duplicate_event_log(conn: sqlite3.Connection, limit: int = 20) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT seen_at, event_id, kafka_partition, kafka_offset FROM duplicate_events "
        "ORDER BY seen_at DESC LIMIT ?", conn, params=(limit,))


def rejected_events(conn: sqlite3.Connection, limit: int = 20) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT received_time, error, substr(raw_payload, 1, 120) AS payload FROM rejected_events "
        "ORDER BY id DESC LIMIT ?", conn, params=(limit,))


def temperature_history(conn: sqlite3.Connection, *, branch: str | None = None, room: str | None = None,
                        sensor: str | None = None, minutes: int = 60, limit: int = 20000) -> pd.DataFrame:
    cutoff = fmt_ts(now_utc() - timedelta(minutes=minutes))
    where = _where(branch, room, sensor, {"branch_id": "branch_id", "storage_room_id": "storage_room_id",
                                          "sensor_id": "sensor_id"})
    connector = " AND" if where else " WHERE"
    query = (
        "SELECT event_time, sensor_id, storage_room_id, temperature_celsius, event_type "
        "FROM raw_events" + where + f"{connector} event_time >= '{cutoff}' "
        "ORDER BY event_time ASC LIMIT " + str(int(limit))
    )
    df = pd.read_sql_query(query, conn)
    if not df.empty:
        df["event_time"] = pd.to_datetime(df["event_time"])
    return df


def temperature_stats(conn: sqlite3.Connection, *, branch: str | None = None, room: str | None = None,
                      sensor: str | None = None, minutes: int = 60) -> dict:
    cutoff = fmt_ts(now_utc() - timedelta(minutes=minutes))
    where = _where(branch, room, sensor, {"branch_id": "branch_id", "storage_room_id": "storage_room_id",
                                          "sensor_id": "sensor_id"})
    connector = " AND" if where else " WHERE"
    row = conn.execute(
        "SELECT COUNT(*), AVG(temperature_celsius), MIN(temperature_celsius), MAX(temperature_celsius) "
        "FROM raw_events" + where + f"{connector} event_time >= ?", (cutoff,)
    ).fetchone()
    return {"count": row[0], "avg": row[1], "min": row[2], "max": row[3]}


def window_aggregates(conn: sqlite3.Connection, *, branch: str | None = None, room: str | None = None,
                      sensor: str | None = None, limit: int = 200) -> pd.DataFrame:
    where = _where(branch, room, sensor, {"storage_room_id": "w.storage_room_id", "sensor_id": "w.sensor_id"})
    if branch:
        where = (where + " AND " if where else " WHERE ") + f"r.branch_id = '{branch}'"
    query = (
        "SELECT w.window_start, w.window_end, w.sensor_id, w.storage_room_id, w.avg_temperature, "
        "w.min_temperature, w.max_temperature, w.readings, w.late_events "
        "FROM window_aggregates w JOIN storage_rooms r ON r.storage_room_id = w.storage_room_id"
        + where + " ORDER BY w.window_start DESC LIMIT " + str(int(limit))
    )
    df = pd.read_sql_query(query, conn)
    if not df.empty:
        df["window_start"] = pd.to_datetime(df["window_start"])
        df["window_end"] = pd.to_datetime(df["window_end"])
    return df


# ---------------------------------------------------------------------------
# C. Alerts
# ---------------------------------------------------------------------------

def incidents(conn: sqlite3.Connection, *, only_active: bool = False) -> pd.DataFrame:
    where = " WHERE i.status IN ('OPEN','CONFIRMED')" if only_active else ""
    query = f"""
        SELECT i.incident_id, i.storage_room_id, r.room_name, i.sensor_id, i.started_at,
               i.last_breach_at, i.confirmed_at, i.resolved_at, i.peak_temperature,
               i.status, i.breach_seconds, i.resolution_reason,
               (SELECT n.status FROM notifications n WHERE n.incident_id = i.incident_id
                 ORDER BY n.attempt_no DESC LIMIT 1) AS notification_status,
               (SELECT n.provider FROM notifications n WHERE n.incident_id = i.incident_id
                 ORDER BY n.attempt_no DESC LIMIT 1) AS notification_provider
        FROM incidents i JOIN storage_rooms r ON r.storage_room_id = i.storage_room_id
        {where}
        ORDER BY i.started_at DESC
    """
    df = pd.read_sql_query(query, conn)
    if not df.empty:
        def duration(row):
            if row["status"] in ("OPEN", "CONFIRMED") or pd.isna(row["resolved_at"]):
                end = now_iso()
            else:
                end = row["resolved_at"]
            return max(seconds_between(row["started_at"], end), 0.0)
        df["duration_seconds"] = df.apply(duration, axis=1)
    return df


def incident_state_counts(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT status, COUNT(*) FROM incidents GROUP BY status").fetchall()
    counts = {r[0]: r[1] for r in rows}
    return {"open": counts.get("OPEN", 0), "confirmed": counts.get("CONFIRMED", 0),
            "resolved": counts.get("RESOLVED", 0), "total": sum(counts.values())}


def notifications(conn: sqlite3.Connection) -> pd.DataFrame:
    # The recipient is masked at the data-access layer - a full phone number
    # must never reach the UI (governance control, CAT 2 P4).
    return pd.read_sql_query(
        "SELECT notification_id, incident_id, channel, status, provider, "
        "CASE WHEN recipient IS NULL OR recipient = '' THEN NULL "
        "ELSE substr(recipient, 1, 5) || '****' || substr(recipient, -3) END AS recipient, api_status, "
        "attempted_at, completed_at, error, substr(response, 1, 160) AS response_preview "
        "FROM notifications ORDER BY attempted_at DESC", conn)


def notification_summary(conn: sqlite3.Connection) -> dict:
    rows = conn.execute("SELECT status, COUNT(*) FROM notifications GROUP BY status").fetchall()
    return {r[0]: r[1] for r in rows}


def unacknowledged_confirmed(conn: sqlite3.Connection) -> pd.DataFrame:
    """Confirmed, still-active incidents with no operator acknowledgement."""
    return pd.read_sql_query(
        "SELECT i.incident_id, r.room_name, i.confirmed_at "
        "FROM incidents i "
        "JOIN storage_rooms r ON r.storage_room_id = i.storage_room_id "
        "LEFT JOIN alert_acknowledgements a ON a.incident_id = i.incident_id "
        "WHERE i.status = 'CONFIRMED' AND a.incident_id IS NULL "
        "ORDER BY i.confirmed_at", conn)


def sms_mode() -> dict:
    """What the SMS integration can actually do right now (no secrets)."""
    s = get_settings()
    if not s.sms_enabled:
        mode, explanation = "DISABLED", "SMS_ENABLED=false - no messages are sent."
    elif not s.at_api_key or not s.at_username:
        mode, explanation = "SIMULATION", "Africa's Talking credentials are missing - local simulation only."
    elif not s.at_recipient_phone:
        mode, explanation = "SIMULATION", "No recipient phone configured - local simulation only."
    else:
        mode, explanation = "SANDBOX", "Sandbox API configured - requests are submitted to Africa's Talking."
    return {
        "mode": mode,
        "explanation": explanation,
        "enabled": s.sms_enabled,
        "credentials": bool(s.at_api_key and s.at_username),
        "recipient": bool(s.at_recipient_phone),
        "base_url": s.at_base_url,
        "sandbox": "sandbox" in s.at_base_url,
    }


# ---------------------------------------------------------------------------
# D. Freshness
# ---------------------------------------------------------------------------

def freshness(conn: sqlite3.Connection) -> dict:
    latest_event = conn.execute("SELECT MAX(event_time) FROM raw_events").fetchone()[0]
    latest_ingest = conn.execute("SELECT MAX(ingestion_time) FROM raw_events").fetchone()[0]
    latest_processed = conn.execute("SELECT MAX(db_write_time) FROM latency_measurements").fetchone()[0]
    latest_refresh = conn.execute("SELECT MAX(refreshed_at) FROM dashboard_refreshes").fetchone()[0]
    now = now_utc()
    lag = seconds_between(latest_event, now_iso()) if latest_event else None
    return {
        "latest_event_time": latest_event,
        "latest_ingestion_time": latest_ingest,
        "latest_processing_time": latest_processed,
        "dashboard_refresh_time": latest_refresh,
        "now": fmt_ts(now),
        "lag_seconds": lag,
    }


# ---------------------------------------------------------------------------
# E. Pipeline health
# ---------------------------------------------------------------------------

def pipeline_counts(conn: sqlite3.Connection) -> dict:
    def one(sql):
        return conn.execute(sql).fetchone()[0]
    return {
        "events_processed": one("SELECT COUNT(*) FROM raw_events"),
        "late_events": one("SELECT COUNT(*) FROM late_events"),
        "duplicate_events": one("SELECT COUNT(*) FROM duplicate_events"),
        "rejected_events": one("SELECT COUNT(*) FROM rejected_events"),
        "windows": one("SELECT COUNT(*) FROM window_aggregates"),
        "incidents": one("SELECT COUNT(*) FROM incidents"),
        "notifications": one("SELECT COUNT(*) FROM notifications"),
        "processing_errors": one("SELECT COUNT(*) FROM processing_errors"),
    }


def recent_errors(conn: sqlite3.Connection, limit: int = 10) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT ts, component, message FROM processing_errors ORDER BY id DESC LIMIT ?",
        conn, params=(limit,))


def offset_log(conn: sqlite3.Connection, limit: int = 12) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT logged_at, group_id, topic, partition, offset, note FROM consumer_offsets_log "
        "ORDER BY id DESC LIMIT ?", conn, params=(limit,))


# ---------------------------------------------------------------------------
# Latency
# ---------------------------------------------------------------------------

def latency_summary(conn: sqlite3.Connection, mode: str = "live", minutes: int | None = None) -> dict:
    # Bounded to the most recent samples so a long-running deployment does not
    # load the entire history just to draw a percentile.
    cutoff_sql, params = "", [mode]
    if minutes:
        cutoff_sql = " AND event_time >= ?"
        params.append(fmt_ts(now_utc() - timedelta(minutes=minutes)))
    values = [r[0] for r in conn.execute(
        "SELECT e2e_latency_ms FROM latency_measurements WHERE mode=? AND e2e_latency_ms IS NOT NULL"
        + cutoff_sql + " ORDER BY event_time DESC LIMIT 5000", params)]
    s = stats.summary(values)
    pipeline = conn.execute(
        "SELECT COUNT(*), AVG(pipeline_latency_ms) FROM latency_measurements WHERE mode=? AND pipeline_latency_ms IS NOT NULL"
        + cutoff_sql, params).fetchone()
    return {"count": s["count"], "min_ms": s["min"], "max_ms": s["max"], "avg_ms": s["avg"],
            "p50_ms": s["p50"], "p95_ms": s["p95"],
            "pipeline_count": pipeline[0], "pipeline_avg_ms": pipeline[1]}


def latency_samples(conn: sqlite3.Connection, mode: str = "live", limit: int = 2000,
                    minutes: int | None = None) -> pd.DataFrame:
    cutoff_sql, params = "", [mode, limit]
    if minutes:
        cutoff_sql = " AND event_time >= ?"
        params.insert(1, fmt_ts(now_utc() - timedelta(minutes=minutes)))
    return pd.read_sql_query(
        "SELECT event_time, e2e_latency_ms, pipeline_latency_ms FROM latency_measurements "
        "WHERE mode=? AND e2e_latency_ms IS NOT NULL" + cutoff_sql + " ORDER BY event_time DESC LIMIT ?",
        conn, params=params)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

def configuration_summary() -> list[dict]:
    """Effective configuration for the settings page. Secrets are never included."""
    s = get_settings()
    return [
        {"Setting": "Kafka bootstrap", "Value": s.kafka_bootstrap},
        {"Setting": "Topics", "Value": f"{s.topic_events}, {s.topic_processed}, {s.topic_alerts}"},
        {"Setting": "Topic partitions", "Value": str(s.topic_partitions)},
        {"Setting": "Consumer group", "Value": s.consumer_group},
        {"Setting": "Database", "Value": display_path(s.db_path)},
        {"Setting": "Window length", "Value": f"{s.window_seconds} s"},
        {"Setting": "Allowed out-of-orderness", "Value": f"{s.allowed_out_of_orderness_seconds} s"},
        {"Setting": "Breach threshold", "Value": f"{s.temperature_threshold_c} °C"},
        {"Setting": "Sustained breach duration", "Value": f"{s.breach_sustain_seconds} s"},
        {"Setting": "SMS enabled", "Value": str(s.sms_enabled)},
        {"Setting": "Africa's Talking username", "Value": s.at_username or "(not set)"},
        {"Setting": "Africa's Talking API key", "Value": "configured (hidden)" if s.at_api_key else "NOT configured"},
        {"Setting": "SMS recipient", "Value": "configured" if s.at_recipient_phone else "not configured (simulation)"},
        {"Setting": "Africa's Talking API base", "Value": s.at_base_url},
    ]
