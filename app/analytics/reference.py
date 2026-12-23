"""Load the synthetic commercial reference CSVs into the analytics warehouse.

Every CSV under ``data/reference/`` becomes a ``ref_<name>`` table.  Lines
starting with ``#`` are provenance comments and are skipped.  The loader also
records where each table came from in ``ref_provenance``.

The reference data is SYNTHETIC - it is generated for the capstone and is not
Savanna Fresh actuals.  Every consumer must label it as such.
"""
from __future__ import annotations

import csv
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


def _infer(value: str):
    if value is None or value == "":
        return None
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


def _table_name(stem: str) -> str:
    return "ref_" + re.sub(r"\W+", "_", stem).lower().strip("_")


def load_reference_data(conn: sqlite3.Connection, reference_dir: str | Path) -> dict[str, int]:
    """(Re)load every CSV in ``reference_dir``. Returns table -> row count."""
    reference_dir = Path(reference_dir)
    if not reference_dir.exists():
        return {}

    conn.execute(
        """CREATE TABLE IF NOT EXISTS ref_provenance (
            table_name  TEXT PRIMARY KEY,
            source_file TEXT NOT NULL,
            label       TEXT NOT NULL,
            loaded_at   TEXT NOT NULL,
            row_count   INTEGER NOT NULL
        )"""
    )
    counts: dict[str, int] = {}
    for csv_path in sorted(reference_dir.glob("*.csv")):
        with csv_path.open(newline="", encoding="utf-8-sig") as handle:
            rows = [line for line in handle if line.strip() and not line.lstrip().startswith("#")]
        reader = csv.DictReader(rows)
        columns = [c.strip() for c in (reader.fieldnames or [])]
        if not columns:
            continue
        table = _table_name(csv_path.stem)
        conn.execute(f'DROP TABLE IF EXISTS "{table}"')
        column_defs = ", ".join(f'"{c}"' for c in columns)
        conn.execute(f'CREATE TABLE "{table}" ({column_defs})')
        records = [
            tuple(_infer((row.get(c) or "").strip()) for c in columns)
            for row in reader
        ]
        conn.executemany(
            f'INSERT INTO "{table}" VALUES ({", ".join("?" for _ in columns)})', records
        )
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
        conn.execute(
            "INSERT OR REPLACE INTO ref_provenance VALUES (?, ?, ?, ?, ?)",
            (table, csv_path.name, "SYNTHETIC - generated for the BIT 2401 capstone", now, len(records)),
        )
        counts[table] = len(records)
    return counts
