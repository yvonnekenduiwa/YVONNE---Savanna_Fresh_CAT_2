"""Benchmark the dashboard data-access queries (old vs new code, same database).

Runs each query several times against the configured SQLite database and
reports median/min/max milliseconds. Works with both the pre-redesign and the
final data_access module: functions that do not exist in one version are
skipped, so the comparison covers the shared ones.

Usage:  python scripts/benchmark_queries.py [--out reports/perf_queries.json]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.dashboard import data_access as da  # noqa: E402

FUNCS = [
    "overview",
    "current_room_temperatures",
    "storage_rooms_overview",
    "sensors_overview",
    "temperature_stats",
    "temperature_history",
    "window_aggregates",
    "incidents",
    "recent_events",
    "latency_summary",
    "pipeline_counts",
]
REPEATS = 5


def bench(fn, conn) -> dict:
    times = []
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        fn(conn)
        times.append((time.perf_counter() - t0) * 1000.0)
    return {"median_ms": round(statistics.median(times), 2),
            "min_ms": round(min(times), 2), "max_ms": round(max(times), 2)}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default=str(ROOT / "reports" / "perf_queries.json"))
    args = parser.parse_args(argv)

    results = {}
    conn = da.connect()
    try:
        for name in FUNCS:
            fn = getattr(da, name, None)
            if fn is None:
                results[name] = {"skipped": "not present in this version"}
                continue
            try:
                results[name] = bench(fn, conn)
            except Exception as exc:  # a query that fails is a result too
                results[name] = {"error": str(exc)[:200]}
    finally:
        conn.close()

    print(f"{'query':28s} {'median ms':>10s} {'min':>8s} {'max':>8s}")
    for name, r in results.items():
        if "median_ms" in r:
            print(f"{name:28s} {r['median_ms']:>10.2f} {r['min_ms']:>8.2f} {r['max_ms']:>8.2f}")
        else:
            print(f"{name:28s} {r.get('skipped') or r.get('error')}")
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(results, indent=2), encoding="utf-8")
    print("written", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
