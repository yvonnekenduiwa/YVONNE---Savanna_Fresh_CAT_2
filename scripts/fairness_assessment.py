"""Group-level fairness assessment for cold-chain alerting.

This is NOT a demographic bias audit: the subjects are storage rooms and
branches, not people.  Two indices are reported, because the direction of
the outcome matters:

- **four-fifths analogue (benefit direction)** - the Week 11 heuristic as
  normally defined, min(rate) / max(rate) over every group with exposure.
  It is reported for completeness, but alerts are a *burden*, not a benefit,
  so a low ratio here is expected and is NOT by itself evidence of unfairness.
- **burden ratio** - max(rate) / median(rate), plus the groups whose rate is
  more than 1.25x the median.  This is the meaningful screening index for a
  burden: it asks whether any group carries disproportionate alert load.

Groups are included when their monitored time is greater than zero.  A
zero-incident group with real exposure is INCLUDED (its rate is 0) - it is
not silently dropped.  Groups without exposure are excluded and counted.

Outputs reports/fairness_results.json and a table on stdout.

Usage: python scripts/fairness_assessment.py
"""
from __future__ import annotations

import json
import sqlite3
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "data" / "analytics.db"
OUT = ROOT / "reports" / "fairness_results.json"

ROOM_SQL = """
SELECT d.room_name AS group_name,
       COALESCE(i.incidents, 0) AS incidents,
       COALESCE(h.monitored_minutes, 0) AS monitored_minutes,
       CASE WHEN COALESCE(h.monitored_minutes, 0) > 0
            THEN 1000.0 * COALESCE(i.incidents, 0) / h.monitored_minutes END AS incidents_per_1000_minutes
FROM dim_storage_room d
LEFT JOIN (SELECT storage_room_key, COUNT(*) AS incidents FROM fact_incident GROUP BY 1) i
       ON i.storage_room_key = d.storage_room_key
LEFT JOIN (SELECT storage_room_key, SUM(monitored_minutes) AS monitored_minutes
           FROM mart_room_health_daily GROUP BY 1) h
       ON h.storage_room_key = d.storage_room_key
WHERE d.is_current = 1
ORDER BY d.room_name
"""

BRANCH_SQL = """
SELECT d.branch_id AS group_name,
       COALESCE(i.incidents, 0) AS incidents,
       COALESCE(h.monitored_minutes, 0) AS monitored_minutes,
       CASE WHEN COALESCE(h.monitored_minutes, 0) > 0
            THEN 1000.0 * COALESCE(i.incidents, 0) / h.monitored_minutes END AS incidents_per_1000_minutes
FROM dim_branch d
LEFT JOIN (SELECT r.branch_id, COUNT(*) AS incidents
           FROM fact_incident f JOIN dim_storage_room r ON r.storage_room_key = f.storage_room_key
           GROUP BY r.branch_id) i ON i.branch_id = d.branch_id
LEFT JOIN (SELECT r.branch_id, SUM(h.monitored_minutes) AS monitored_minutes
           FROM mart_room_health_daily h JOIN dim_storage_room r ON r.storage_room_key = h.storage_room_key
           GROUP BY r.branch_id) h ON h.branch_id = d.branch_id
ORDER BY d.branch_id
"""


def indices(rows: list[dict]) -> dict:
    """Fairness indices for one grouping. Zero-rate groups with exposure are included."""
    with_exposure = [r for r in rows if r["monitored_minutes"] > 0]
    without_exposure = [r for r in rows if r["monitored_minutes"] <= 0]
    rates = [r["incidents_per_1000_minutes"] for r in with_exposure]
    if len(rates) < 2:
        return {"error": "not enough groups with exposure"}
    median = statistics.median(rates)
    nonzero = [x for x in rates if x > 0]
    return {
        "groups_included": len(rates),
        "groups_excluded_no_exposure": len(without_exposure),
        "excluded_groups": [r["group"] for r in without_exposure],
        "min_rate": round(min(rates), 4),
        "max_rate": round(max(rates), 4),
        "median_rate": round(median, 4),
        "four_fifths_benefit_direction": round(min(rates) / max(rates), 4) if max(rates) else None,
        "four_fifths_nonzero_groups_only": round(min(nonzero) / max(nonzero), 4) if len(nonzero) >= 2 else None,
        "burden_ratio_max_over_median": round(max(rates) / median, 4) if median else None,
        "groups_above_125pct_median": [
            r["group"] for r in with_exposure
            if median and r["incidents_per_1000_minutes"] > 1.25 * median
        ],
        "direction_note": (
            "Alerts are a burden, not a benefit: the four-fifths ratio in benefit direction is "
            "reported for completeness but is not by itself evidence of unfairness. The burden "
            "ratio identifies groups carrying disproportionate alert load."
        ),
    }


def assess(conn: sqlite3.Connection, sql: str) -> dict:
    rows = [
        dict(zip(("group", "incidents", "monitored_minutes", "incidents_per_1000_minutes"), r))
        for r in conn.execute(sql)
    ]
    return {"groups": rows, "indices": indices(rows)}


def main() -> int:
    conn = sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)
    try:
        result = {
            "definition": "Rate = confirmed incidents per 1,000 monitored room-minutes",
            "method": "Zero-rate groups with exposure are included; groups without exposure are excluded and counted",
            "by_room": assess(conn, ROOM_SQL),
            "by_branch": assess(conn, BRANCH_SQL),
            "note": "Four-fifths is a heuristic, not a legal standard; a group here is a room or branch, not a person.",
        }
    finally:
        conn.close()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=2), encoding="utf-8")

    for scope in ("by_room", "by_branch"):
        print(f"\n{scope}:")
        print(f"{'group':28s} {'incidents':>9s} {'monitored_min':>14s} {'per_1000_min':>13s}")
        for r in result[scope]["groups"]:
            rate = "-" if r["incidents_per_1000_minutes"] is None else f"{r['incidents_per_1000_minutes']:.4f}"
            print(f"{r['group']:28s} {r['incidents']:9d} {r['monitored_minutes']:14.2f} {rate:>13s}")
        print("indices:", json.dumps(result[scope]["indices"], indent=2))
    print(f"\nwritten: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
