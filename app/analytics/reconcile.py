"""Cross-layer reconciliation for the analytical warehouse.

The identity set is defined in Report 003 v1.1 section 8.12:

    consumed = rejected + duplicate + accepted
    accepted = accepted_on_time + accepted_late
    count(raw_events) = accepted
    late_events is a subset of raw_events  (never added again)

Each check compares two scalar SQL results and records PASS / FAIL / WARN in
``reconciliation_results``.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class Check:
    id: str
    description: str
    actual_sql: str
    expected_sql: str | None = None  # None means literal 0
    severity: str = "FAIL"  # FAIL | WARN


def checks() -> list[Check]:
    result = []
    # Bronze mirrors the operational source table exactly.
    for name in (
        "raw_events", "window_aggregates", "incidents", "notifications", "latency_measurements",
        "rejected_events", "duplicate_events", "late_events", "branches", "storage_rooms", "sensors",
        "alert_acknowledgements",
    ):
        result.append(Check(
            id=f"REC-BRZ-{name}",
            description=f"Bronze {name} row count equals the operational source",
            actual_sql=f"SELECT COUNT(*) FROM brz_{name}",
            expected_sql=f"SELECT COUNT(*) FROM src.{name}",
        ))
    result += [
        Check("REC-20", "Accepted events equal raw event rows",
              "SELECT COUNT(*) FROM fact_temperature_event", "SELECT COUNT(*) FROM brz_raw_events"),
        Check("REC-21", "Every late event exists in raw events (no double counting)",
              "SELECT COUNT(*) FROM brz_late_events l WHERE NOT EXISTS (SELECT 1 FROM brz_raw_events r WHERE r.event_id = l.event_id)"),
        Check("REC-22", "Every duplicate refers to an already accepted event",
              "SELECT COUNT(*) FROM brz_duplicate_events d WHERE NOT EXISTS (SELECT 1 FROM brz_raw_events r WHERE r.event_id = d.event_id)"),
        Check("REC-23", "Rejected events with a parseable event_id are not in raw events",
              """SELECT COUNT(*) FROM brz_rejected_events j
                 WHERE j.raw_payload IS NOT NULL AND json_valid(j.raw_payload)
                   AND json_extract(j.raw_payload, '$.event_id') IS NOT NULL
                   AND json_extract(j.raw_payload, '$.event_id') IN (SELECT event_id FROM brz_raw_events)"""),
        Check("REC-24", "Late events do not exceed accepted events",
              "SELECT CASE WHEN (SELECT COUNT(*) FROM brz_late_events) > (SELECT COUNT(*) FROM brz_raw_events) THEN 1 ELSE 0 END"),
        Check("REC-25", "Window aggregates equal the Bronze window rows",
              "SELECT COUNT(*) FROM fact_window_aggregate", "SELECT COUNT(*) FROM brz_window_aggregates"),
        Check("REC-26", "Incidents equal the Bronze incident rows",
              "SELECT COUNT(*) FROM fact_incident", "SELECT COUNT(*) FROM brz_incidents"),
        Check("REC-27", "Notification attempts equal the Bronze notification rows",
              "SELECT COUNT(*) FROM fact_notification", "SELECT COUNT(*) FROM brz_notifications"),
        Check("REC-28", "Latency samples equal the Bronze latency rows",
              "SELECT COUNT(*) FROM fact_latency", "SELECT COUNT(*) FROM brz_latency_measurements"),
        Check("REC-29", "Every accepted event has exactly one latency sample",
              "SELECT COUNT(DISTINCT event_id) FROM fact_latency", "SELECT COUNT(*) FROM brz_raw_events"),
        Check("REC-31", "No duplicated event_id in raw events",
              "SELECT COUNT(*) - COUNT(DISTINCT event_id) FROM brz_raw_events"),
        # Offsets include replayed messages and earlier resets, so this can only be advisory.
        Check("REC-30", "Advisory: committed broker offsets vs classified messages",
              "SELECT (SELECT COALESCE(SUM(max_offset), 0) + COUNT(*) FROM (SELECT MAX(offset) AS max_offset FROM brz_consumer_offsets GROUP BY partition))",
              "SELECT (SELECT COUNT(*) FROM brz_raw_events) + (SELECT COUNT(*) FROM brz_duplicate_events) + (SELECT COUNT(*) FROM brz_rejected_events)",
              severity="WARN"),
    ]
    return result


def run_reconciliation(conn: sqlite3.Connection, run_id: str, now: str | None = None) -> dict:
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    results = []
    for check in checks():
        actual = conn.execute(check.actual_sql).fetchone()[0]
        expected = 0 if check.expected_sql is None else conn.execute(check.expected_sql).fetchone()[0]
        if actual == expected:
            status = "PASS"
        else:
            status = "FAIL" if check.severity == "FAIL" else "WARN"
        conn.execute(
            "INSERT OR REPLACE INTO reconciliation_results "
            "(run_id, check_id, description, expected, actual, status, details, checked_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (run_id, check.id, check.description, str(expected), str(actual), status,
             "" if status == "PASS" else f"expected {expected}, got {actual}", now),
        )
        results.append({"check_id": check.id, "status": status, "expected": expected, "actual": actual})
    conn.commit()
    return {
        "total": len(results),
        "passed": sum(1 for r in results if r["status"] == "PASS"),
        "failed": sum(1 for r in results if r["status"] == "FAIL"),
        "warned": sum(1 for r in results if r["status"] == "WARN"),
        "results": results,
    }
