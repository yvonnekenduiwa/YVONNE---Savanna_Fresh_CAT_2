"""Shared helpers for the analytics tests.

Builds a small but complete operational fixture database (schema + fleet +
consistent event history) plus the synthetic reference data, so the analytics
ELT can be exercised without touching the real operational database.
"""
from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

from app.analytics import source
from app.database import db

_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "generate_reference_data.py"
_spec = importlib.util.spec_from_file_location("generate_reference_data", _SCRIPT)
generate_reference_data = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(generate_reference_data)

RULE_CONFIG = {
    "temperature_threshold_c": 8.0,
    "breach_sustain_seconds": 300,
    "window_seconds": 300,
    "allowed_out_of_orderness_seconds": 120,
}

EVENTS = [
    # event_id, sensor_id, room_id, branch_id, event_time, temperature
    ("EVT-001", "CR-NBO-01A", "ROOM-NBO-01", "BR-NBO", "2026-12-01T10:00:00.000000Z", 4.0),
    ("EVT-002", "CR-M118", "ROOM-NKR-01", "BR-NKR", "2026-12-01T10:01:00.000000Z", 6.5),
    ("EVT-003", "CR-MSA-01A", "ROOM-MSA-01", "BR-MSA", "2026-12-01T10:02:00.000000Z", 2.0),
]


def make_ops_db(path: Path) -> Path:
    """Create a consistent operational fixture database."""
    db.init_db(path, seed=True)
    conn = sqlite3.connect(path)
    try:
        for event_id, sensor_id, room_id, branch_id, event_time, temp in EVENTS:
            conn.execute(
                """INSERT INTO raw_events
                   (event_id, sensor_id, storage_room_id, branch_id, event_time, ingestion_time,
                    received_time, temperature_celsius, humidity_percentage, event_type, is_simulated,
                    mode, kafka_partition, kafka_offset, payload)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 55.0, 'temperature', 1, 'live', 0, 1, '{}')""",
                (event_id, sensor_id, room_id, branch_id, event_time, event_time, event_time, temp),
            )
        # EVT-002 arrived after its window closed - a late event, still stored once.
        conn.execute(
            "INSERT INTO late_events (event_id, sensor_id, event_time, arrived_at, window_start, reason) "
            "VALUES ('EVT-002', 'CR-M118', '2026-12-01T10:01:00.000000Z', '2026-12-01T10:20:00.000000Z', '2026-12-01T10:00:00.000000Z', 'window closed')"
        )
        # EVT-001 was delivered a second time - recorded, never stored twice.
        conn.execute(
            "INSERT INTO duplicate_events (event_id, seen_at, kafka_partition, kafka_offset) "
            "VALUES ('EVT-001', '2026-12-01T10:03:00.000000Z', 0, 1)"
        )
        conn.execute(
            "INSERT INTO rejected_events (received_time, error, raw_payload) "
            "VALUES ('2026-12-01T10:04:00.000000Z', 'missing field', '{\"broken\": true}')"
        )
        conn.execute(
            """INSERT INTO window_aggregates
               (window_id, sensor_id, storage_room_id, window_start, window_end, avg_temperature,
                min_temperature, max_temperature, readings, late_events, emitted_at)
               VALUES ('W-001', 'CR-NBO-01A', 'ROOM-NBO-01', '2026-12-01T10:00:00.000000Z',
                       '2026-12-01T10:05:00.000000Z', 4.1, 3.8, 4.4, 5, 0, '2026-12-01T10:05:10.000000Z')"""
        )
        conn.execute(
            """INSERT INTO incidents
               (incident_id, storage_room_id, sensor_id, started_at, last_breach_at, confirmed_at,
                resolved_at, peak_temperature, status, breach_seconds, resolution_reason)
               VALUES ('INC-001', 'ROOM-NKR-01', 'CR-M118', '2026-12-01T10:00:00.000000Z',
                       '2026-12-01T10:10:00.000000Z', '2026-12-01T10:06:00.000000Z',
                       '2026-12-01T10:12:00.000000Z', 9.4, 'RESOLVED', 320, 'recovered')"""
        )
        conn.execute(
            """INSERT INTO incidents
               (incident_id, storage_room_id, sensor_id, started_at, last_breach_at, confirmed_at,
                resolved_at, peak_temperature, status, breach_seconds, resolution_reason)
               VALUES ('INC-002', 'ROOM-MSA-01', 'CR-MSA-01A', '2026-12-01T11:00:00.000000Z',
                       '2026-12-01T11:07:00.000000Z', '2026-12-01T11:06:00.000000Z',
                       NULL, 5.2, 'CONFIRMED', 400, NULL)"""
        )
        conn.execute(
            """INSERT INTO notifications
               (notification_id, incident_id, channel, status, provider, recipient, message,
                api_status, response, attempted_at, completed_at, error, attempt_no)
               VALUES ('NOT-001', 'INC-001', 'sms', 'SIMULATED', 'simulation', '+254700000000',
                       'Cold room breach', NULL, NULL, '2026-12-01T10:06:05.000000Z',
                       '2026-12-01T10:06:05.000000Z', NULL, 1)"""
        )
        for event_id, _, _, _, event_time, _ in EVENTS:
            conn.execute(
                """INSERT INTO latency_measurements
                   (event_id, event_time, ingestion_time, processing_time, db_write_time,
                    dashboard_observed_at, mode, pipeline_latency_ms, e2e_latency_ms)
                   VALUES (?, ?, ?, ?, ?, ?, 'live', 120.0, 850.0)""",
                (event_id, event_time, event_time, event_time, event_time, event_time),
            )
        # The operator acknowledged INC-001 two minutes after confirmation (MTTA source).
        conn.execute(
            "INSERT INTO alert_acknowledgements (incident_id, acknowledged_at, acknowledged_by, note) "
            "VALUES ('INC-001', '2026-12-01T10:08:00.000000Z', 'operator', 'checked')"
        )
        # A consistent committed-offset history: 5 consumed messages (3 accepted + 1 duplicate + 1 rejected).
        conn.execute(
            "INSERT INTO consumer_offsets_log (group_id, topic, partition, offset, logged_at, note) "
            "VALUES ('cold-chain-processor', 'cold-chain-temperature-events', 0, 4, '2026-12-01T10:05:00.000000Z', 'batch')"
        )
        conn.commit()
    finally:
        conn.close()
    return path


def make_reference_dir(path: Path) -> Path:
    generate_reference_data.main(["--out", str(path)])
    return path


def add_supplier_version(reference_dir: Path, supplier_id: str = "SUP-01",
                         new_certification: str = "Premium Certified") -> None:
    """Append a new supplier version so the SCD2 change path is exercised."""
    import csv

    path = reference_dir / "suppliers.csv"
    lines = path.read_text(encoding="utf-8").splitlines()
    header_index = next(i for i, line in enumerate(lines) if not line.startswith("#"))
    banner = lines[:header_index]
    rows = list(csv.DictReader(lines[header_index:]))
    fields = list(rows[0].keys())
    updated = []
    for row in rows:
        if row["supplier_id"] == supplier_id and row["valid_to"] == "":
            row["valid_to"] = "2026-12-01"
            updated.append(dict(row))
            new_row = dict(row)
            new_row["valid_from"] = "2026-12-01"
            new_row["valid_to"] = ""
            new_row["certification"] = new_certification
            updated.append(new_row)
        else:
            updated.append(row)
    with path.open("w", newline="", encoding="utf-8") as handle:
        for line in banner:
            handle.write(line + "\n")
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(updated)


def prepare_workspace(tmp_path: Path) -> dict:
    """Create the fixture operational DB and reference data under ``tmp_path``."""
    ops = make_ops_db(tmp_path / "ops.db")
    reference = make_reference_dir(tmp_path / "reference")
    return {
        "ops_db": ops,
        "reference_dir": reference,
        "analytics_db": tmp_path / "analytics.db",
        "snapshot_dir": tmp_path / "snapshot",
        "fingerprint": source.fingerprint(ops),
    }
