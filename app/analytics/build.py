"""ELT build runner for the analytical warehouse.

Usage::

    python -m app.analytics.build                 # full build from coldchain.db
    python -m app.analytics.build --select bronze
    python -m app.analytics.build --full-refresh  # drop and rebuild every model
    python -m app.analytics.build --keep-snapshot

The operational database is read through a consistent snapshot and is never
modified.  Every model runs in its own transaction; the dependency graph comes
from ``{{ ref('...') }}`` in the SQL files.
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from app.analytics import reconcile as reconcile_mod
from app.analytics import source
from app.analytics.dq import run_dq
from app.analytics.models import Model, discover, resolve_order
from app.analytics.reference import load_reference_data
from app.analytics.scd2 import apply_scd2

ANALYTICS_ROOT = Path(__file__).resolve().parent
MODELS_DIR = ANALYTICS_ROOT / "models"
DQ_RULES_PATH = ANALYTICS_ROOT / "dq_rules.yml"

META_DDL = """
CREATE TABLE IF NOT EXISTS analytics_build_runs (
    run_id     TEXT NOT NULL,
    model      TEXT NOT NULL,
    layer      TEXT NOT NULL,
    started_at TEXT NOT NULL,
    finished_at TEXT NOT NULL,
    rows       INTEGER,
    status     TEXT NOT NULL,
    error      TEXT,
    PRIMARY KEY (run_id, model)
);
CREATE TABLE IF NOT EXISTS dq_test_results (
    run_id     TEXT NOT NULL,
    rule_id    TEXT NOT NULL,
    model      TEXT NOT NULL,
    rule_type  TEXT NOT NULL,
    severity   TEXT NOT NULL,
    failures   INTEGER NOT NULL,
    status     TEXT NOT NULL,
    details    TEXT,
    checked_at TEXT NOT NULL,
    PRIMARY KEY (run_id, rule_id)
);
CREATE TABLE IF NOT EXISTS reconciliation_results (
    run_id      TEXT NOT NULL,
    check_id    TEXT NOT NULL,
    description TEXT NOT NULL,
    expected    TEXT,
    actual      TEXT,
    status      TEXT NOT NULL,
    details     TEXT,
    checked_at  TEXT NOT NULL,
    PRIMARY KEY (run_id, check_id)
);
CREATE TABLE IF NOT EXISTS analytics_build_state (
    id           INTEGER PRIMARY KEY CHECK (id = 1),
    last_run_id  TEXT NOT NULL,
    source_path  TEXT NOT NULL,
    source_sha256 TEXT NOT NULL,
    source_size  INTEGER NOT NULL,
    status       TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cfg_business_rules (
    rule_id TEXT PRIMARY KEY,
    temperature_threshold_c REAL NOT NULL,
    breach_sustain_seconds INTEGER NOT NULL,
    window_seconds INTEGER NOT NULL,
    allowed_out_of_orderness_seconds INTEGER NOT NULL,
    effective_from TEXT NOT NULL
);
"""

OPEN_START = "1900-01-01T00:00:00.000000Z"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def new_run_id() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]


def ensure_meta(conn: sqlite3.Connection) -> None:
    conn.executescript(META_DDL)


def record_rule_config(conn: sqlite3.Connection, rule_config: dict, now: str) -> None:
    """Record the business-alert rule in force for this build (dim_rule source)."""
    rule_id = "T{}-S{}-W{}".format(
        rule_config["temperature_threshold_c"],
        rule_config["breach_sustain_seconds"],
        rule_config["window_seconds"],
    )
    existing = conn.execute("SELECT COUNT(*) FROM cfg_business_rules").fetchone()[0]
    conn.execute(
        "INSERT OR IGNORE INTO cfg_business_rules VALUES (?, ?, ?, ?, ?, ?)",
        (
            rule_id,
            rule_config["temperature_threshold_c"],
            rule_config["breach_sustain_seconds"],
            rule_config["window_seconds"],
            rule_config.get("allowed_out_of_orderness_seconds", 120),
            OPEN_START if existing == 0 else now,
        ),
    )


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    return conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone() is not None


def _materialise(conn: sqlite3.Connection, model: Model, now: str) -> None:
    target, tmp = model.name, f"{model.name}__tmp"
    if model.materialization == "rebuild":
        conn.execute(f'DROP TABLE IF EXISTS "{target}"')
        conn.execute(f'ALTER TABLE "{tmp}" RENAME TO "{target}"')
    elif model.materialization == "upsert":
        pk = ", ".join(f'"{c}"' for c in model.natural_key)
        if not _table_exists(conn, target):
            conn.execute(f'CREATE TABLE "{target}" AS SELECT * FROM "{tmp}"')
            conn.execute(f'CREATE UNIQUE INDEX "ux_{target}_pk" ON "{target}" ({pk})')
            conn.execute(f'DROP TABLE "{tmp}"')
        else:
            conn.execute(f'DELETE FROM "{target}" WHERE ({pk}) IN (SELECT {pk} FROM "{tmp}")')
            conn.execute(f'INSERT INTO "{target}" SELECT * FROM "{tmp}"')
            conn.execute(f'DROP TABLE "{tmp}"')
    elif model.materialization == "scd2":
        apply_scd2(conn, model, now=now)
        conn.execute(f'DROP TABLE "{tmp}"')
    else:  # pragma: no cover - guarded by models.parse_model
        raise ValueError(f"unknown materialization {model.materialization!r}")


def _record_run(conn: sqlite3.Connection, run_id: str, model: Model, started: str,
                rows: int | None, status: str, error: str | None) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO analytics_build_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (run_id, model.name, model.layer, started, utc_now(), rows, status, error),
    )


def _selection(models: dict[str, Model], order: list[Model], select: list[str] | None) -> list[Model]:
    """Selected models (by name or layer) plus their transitive dependencies."""
    if not select:
        return order
    wanted = set()
    for item in select:
        matches = {m.name for m in models.values() if m.layer == item} | ({item} if item in models else set())
        if not matches:
            raise SystemExit(f"--select {item!r} matches no model or layer")
        wanted |= matches

    def add_with_deps(name: str) -> None:
        if name in wanted_by_deps:
            return
        wanted_by_deps.add(name)
        for ref in models[name].refs:
            add_with_deps(ref)

    wanted_by_deps: set[str] = set()
    for name in list(wanted):
        add_with_deps(name)
    return [m for m in order if m.name in wanted_by_deps]


def build(
    ops_db: str | Path,
    analytics_db: str | Path,
    reference_dir: str | Path | None = None,
    models_dir: str | Path = MODELS_DIR,
    dq_rules_path: str | Path = DQ_RULES_PATH,
    full_refresh: bool = False,
    run_dq_checks: bool = True,
    run_reconciliation: bool = True,
    keep_snapshot: bool = False,
    snapshot_dir: str | Path | None = None,
    select: list[str] | None = None,
    rule_config: dict | None = None,
    quiet: bool = False,
) -> dict:
    """Execute the ELT build and return a structured summary."""

    def log(message: str) -> None:
        if not quiet:
            print(message)

    ops_db = Path(ops_db)
    analytics_db = Path(analytics_db)
    before = source.fingerprint(ops_db)
    snapshot_dir = Path(snapshot_dir) if snapshot_dir else analytics_db.parent / "run" / "snapshot"
    snapshot = source.make_snapshot(ops_db, snapshot_dir / "source_snapshot.db")
    log(f"snapshot: {snapshot} ({before.size} bytes)")

    models = discover(models_dir)
    order = _selection(models, resolve_order(models), select)
    run_id = new_run_id()
    now = utc_now()
    analytics_db.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(analytics_db)
    conn.isolation_level = None  # explicit transactions
    conn.row_factory = sqlite3.Row
    summaries = []
    try:
        ensure_meta(conn)
        if rule_config:
            record_rule_config(conn, rule_config, now)
        conn.execute("ATTACH DATABASE ? AS src", (str(snapshot),))
        if reference_dir:
            counts = load_reference_data(conn, reference_dir)
            if counts:
                log(f"reference data: {counts}")
        if full_refresh:
            # Derived metric views reference Gold tables - drop them before the tables.
            views = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'view'")]
            for view in views:
                conn.execute(f'DROP VIEW IF EXISTS "{view}"')
            for model in reversed(order):
                conn.execute(f'DROP TABLE IF EXISTS "{model.name}"')
            log(f"full refresh: dropped {len(order)} models and {len(views)} views")

        for model in order:
            started = utc_now()
            try:
                conn.execute("BEGIN")
                conn.execute(f'DROP TABLE IF EXISTS "{model.name}__tmp"')
                conn.execute(f'CREATE TABLE "{model.name}__tmp" AS {model.compiled_sql()}')
                _materialise(conn, model, now)
                rows = conn.execute(f'SELECT COUNT(*) FROM "{model.name}"').fetchone()[0]
                conn.execute("COMMIT")
            except Exception as exc:
                conn.execute("ROLLBACK")
                _record_run(conn, run_id, model, started, None, "FAILED", str(exc))
                raise RuntimeError(f"model {model.name} failed: {exc}") from exc
            _record_run(conn, run_id, model, started, rows, "SUCCESS", None)
            summaries.append({"model": model.name, "layer": model.layer, "rows": rows, "status": "SUCCESS"})
            log(f"  {model.layer:6s} {model.name:28s} {rows:>8d} rows")

        dq_summary = None
        if run_dq_checks and Path(dq_rules_path).exists():
            dq_summary = run_dq(conn, dq_rules_path, run_id)
            log(f"DQ: {dq_summary['passed']}/{dq_summary['total']} passed, "
                f"{dq_summary['failed']} failed ({dq_summary['critical_failed']} critical)")

        rec_summary = None
        if run_reconciliation:
            rec_summary = reconcile_mod.run_reconciliation(conn, run_id)
            log(f"reconciliation: {rec_summary['passed']}/{rec_summary['total']} passed, "
                f"{rec_summary['failed']} failed, {rec_summary['warned']} warned")

        conn.execute("DETACH DATABASE src")
    finally:
        conn.close()
        if not keep_snapshot and snapshot.exists():
            snapshot.unlink()

    after = source.fingerprint(ops_db)
    source_changed = before != after
    if source_changed:
        log("WARNING: the operational database was written by another process during the build; "
            "the analytics connections are read-only, so this change is not attributable to the build.")

    status = "SUCCESS"
    if any(s["status"] != "SUCCESS" for s in summaries):
        status = "FAILED"
    if dq_summary and dq_summary["critical_failed"]:
        status = "FAILED"
    if rec_summary and rec_summary["failed"]:
        status = "FAILED"

    with sqlite3.connect(analytics_db) as state_conn:
        state_conn.execute(
            "INSERT OR REPLACE INTO analytics_build_state VALUES (1, ?, ?, ?, ?, ?, ?)",
            (run_id, str(ops_db), after.sha256, after.size, status, utc_now()),
        )

    return {
        "run_id": run_id,
        "status": status,
        "analytics_db": str(analytics_db),
        "snapshot": str(snapshot),
        "models": summaries,
        "dq": dq_summary,
        "reconciliation": rec_summary,
        "source_fingerprint": after.as_dict(),
        "source_changed_during_build": source_changed,
    }


def main(argv: list[str] | None = None) -> int:
    from app.common.config import get_settings

    settings = get_settings()
    parser = argparse.ArgumentParser(prog="app.analytics.build", description=__doc__)
    parser.add_argument("--ops-db", default=str(settings.db_path))
    parser.add_argument("--analytics-db", default=str(settings.db_path.parent / "analytics.db"))
    parser.add_argument("--reference-dir", default=str(settings.db_path.parent / "reference"))
    parser.add_argument("--select", nargs="+", default=None, help="model names or layers")
    parser.add_argument("--full-refresh", action="store_true")
    parser.add_argument("--keep-snapshot", action="store_true")
    parser.add_argument("--no-dq", action="store_true")
    parser.add_argument("--no-reconcile", action="store_true")
    args = parser.parse_args(argv)

    summary = build(
        ops_db=args.ops_db,
        analytics_db=args.analytics_db,
        reference_dir=args.reference_dir if Path(args.reference_dir).exists() else None,
        full_refresh=args.full_refresh,
        run_dq_checks=not args.no_dq,
        run_reconciliation=not args.no_reconcile,
        keep_snapshot=args.keep_snapshot,
        select=args.select,
        rule_config={
            "temperature_threshold_c": settings.temperature_threshold_c,
            "breach_sustain_seconds": settings.breach_sustain_seconds,
            "window_seconds": settings.window_seconds,
            "allowed_out_of_orderness_seconds": settings.allowed_out_of_orderness_seconds,
        },
    )
    print(f"build {summary['run_id']}: {summary['status']}")
    return 0 if summary["status"] == "SUCCESS" else 1


if __name__ == "__main__":
    sys.exit(main())
