"""CLI: quick operational summary of the cold-chain database.

Usage: python -m app.database.inspect [--incidents] [--latency]
"""
from __future__ import annotations

import argparse

from app.database import db


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--incidents", action="store_true", help="list incidents")
    parser.add_argument("--latency", action="store_true", help="latency summary")
    args = parser.parse_args(argv)

    with db.session() as conn:
        counts = {
            "raw_events": conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0],
            "rejected_events": conn.execute("SELECT COUNT(*) FROM rejected_events").fetchone()[0],
            "duplicate_events": conn.execute("SELECT COUNT(*) FROM duplicate_events").fetchone()[0],
            "late_events": conn.execute("SELECT COUNT(*) FROM late_events").fetchone()[0],
            "window_aggregates": conn.execute("SELECT COUNT(*) FROM window_aggregates").fetchone()[0],
            "incidents": conn.execute("SELECT COUNT(*) FROM incidents").fetchone()[0],
            "notifications": conn.execute("SELECT COUNT(*) FROM notifications").fetchone()[0],
            "latency_samples": conn.execute("SELECT COUNT(*) FROM latency_measurements").fetchone()[0],
            "processing_errors": conn.execute("SELECT COUNT(*) FROM processing_errors").fetchone()[0],
        }
        for name, value in counts.items():
            print(f"{name:>18}: {value}")

        print("\nlatest events:")
        for row in conn.execute(
            "SELECT sensor_id, event_time, temperature_celsius, mode FROM raw_events ORDER BY event_time DESC LIMIT 5"
        ).fetchall():
            print(" ", tuple(row))

        print("\nincidents by status:")
        for row in conn.execute("SELECT status, COUNT(*) FROM incidents GROUP BY status").fetchall():
            print(" ", tuple(row))

        if args.incidents:
            print("\nincidents:")
            for row in conn.execute(
                "SELECT incident_id, storage_room_id, started_at, status, peak_temperature, breach_seconds "
                "FROM incidents ORDER BY started_at"
            ).fetchall():
                print(" ", tuple(row))

        if args.latency:
            print("\nlatency (live events, e2e ms):")
            row = conn.execute(
                "SELECT COUNT(*), MIN(e2e_latency_ms), MAX(e2e_latency_ms), AVG(e2e_latency_ms) "
                "FROM latency_measurements WHERE mode='live' AND e2e_latency_ms IS NOT NULL"
            ).fetchone()
            print("  count/min/max/avg:", tuple(row))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
