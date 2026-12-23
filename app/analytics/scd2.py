"""Hash-based SCD Type 2 merge for analytical dimensions.

The model's SQL produces the *source versions* of a dimension (one row per
natural key and version, oldest first).  This module keeps the target table's
history correct and idempotent:

- first load: every source version is inserted with its own validity interval;
- later loads: the latest source version is compared by hash with the current
  row - unchanged rows are left alone, changed rows close the current version
  and insert the next one;
- historical source versions already superseded are skipped, so a rebuild
  never resurrects old versions.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from app.analytics.models import Model


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def row_hash(row: sqlite3.Row, tracked: tuple[str, ...]) -> str:
    payload = json.dumps([row[c] for c in tracked], default=str, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def _where_key(natural_key: tuple[str, ...]) -> str:
    return " AND ".join(f'"{c}" = ?' for c in natural_key)


def apply_scd2(conn: sqlite3.Connection, model: Model, now: str | None = None) -> int:
    """Merge ``<model>__tmp`` into the SCD2 table ``<model>``. Returns rows inserted."""
    now = now or utc_now()
    target, tmp = model.name, f"{model.name}__tmp"
    natural_key, tracked = model.natural_key, model.tracked
    effective = model.effective_from
    surrogate = model.surrogate_key or f"{target}_key"
    # The first version is open-ended in the past so historical facts can join it.
    open_start = "1900-01-01T00:00:00.000000Z"

    tmp_columns = [r[1] for r in conn.execute(f'PRAGMA table_info("{tmp}")')]
    missing = [c for c in natural_key + tracked if c not in tmp_columns]
    if missing:
        raise ValueError(f"{target}: source is missing columns {missing}")
    if effective and effective not in tmp_columns:
        raise ValueError(f"{target}: effective_from column {effective!r} not in source")
    if set(natural_key) & set(tracked):
        raise ValueError(f"{target}: natural key and tracked columns overlap")

    attribute_columns = list(dict.fromkeys(natural_key + tracked))
    attribute_defs = ", ".join(f'"{c}"' for c in attribute_columns)
    conn.execute(
        f'''CREATE TABLE IF NOT EXISTS "{target}" (
            "{surrogate}" INTEGER PRIMARY KEY,
            {attribute_defs},
            valid_from TEXT NOT NULL,
            valid_to TEXT,
            is_current INTEGER NOT NULL DEFAULT 1,
            version INTEGER NOT NULL DEFAULT 1,
            change_hash TEXT NOT NULL
        )'''
    )

    order = ", ".join(f'"{c}"' for c in natural_key)
    if effective:
        order += f', "{effective}"'
    order += ", rowid"
    source_rows = conn.execute(f'SELECT * FROM "{tmp}" ORDER BY {order}').fetchall()

    inserted = 0
    for row in source_rows:
        key_values = tuple(row[c] for c in natural_key)
        current = conn.execute(
            f'SELECT * FROM "{target}" WHERE {_where_key(natural_key)} AND is_current = 1',
            key_values,
        ).fetchone()
        digest = row_hash(row, tracked)
        effective_value = row[effective] if effective else None

        if current is None:
            conn.execute(
                f'INSERT INTO "{target}" ({attribute_defs}, valid_from, valid_to, is_current, version, change_hash) '
                f'VALUES ({", ".join("?" for _ in attribute_columns)}, ?, NULL, 1, 1, ?)',
                tuple(row[c] for c in attribute_columns) + (effective_value or open_start, digest),
            )
            inserted += 1
            continue

        if current["change_hash"] == digest:
            continue
        if effective_value and effective_value <= current["valid_from"]:
            # A historical source version that is already superseded.
            continue

        close_at = effective_value or now
        conn.execute(
            f'UPDATE "{target}" SET valid_to = ?, is_current = 0 WHERE "{surrogate}" = ?',
            (close_at, current[surrogate]),
        )
        conn.execute(
            f'INSERT INTO "{target}" ({attribute_defs}, valid_from, valid_to, is_current, version, change_hash) '
            f'VALUES ({", ".join("?" for _ in attribute_columns)}, ?, NULL, 1, ?, ?)',
            tuple(row[c] for c in attribute_columns) + (close_at, current["version"] + 1, digest),
        )
        inserted += 1

    return inserted
