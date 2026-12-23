"""Declarative data-quality tests for the analytical warehouse.

Rules live in ``app/analytics/dq_rules.yml`` and are executed after every
build.  Results are written to ``dq_test_results``; a CRITICAL failure makes
the build fail.
"""
from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import yaml

IDENT_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
RULE_TYPES = {
    "not_null", "unique", "accepted_values", "range", "referential_integrity",
    "freshness", "row_count", "scd2_one_current", "scd2_no_overlap",
}


def _ident(name: str) -> str:
    if not isinstance(name, str) or not IDENT_RE.match(name):
        raise ValueError(f"unsafe SQL identifier: {name!r}")
    return name


def load_rules(path: str | Path) -> list[dict]:
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    rules = data.get("rules", [])
    ids = [r.get("id") for r in rules]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate DQ rule id")
    for rule in rules:
        if rule.get("type") not in RULE_TYPES:
            raise ValueError(f"{rule.get('id')}: unknown rule type {rule.get('type')!r}")
        _ident(rule["model"])
    return rules


def check_rule(conn: sqlite3.Connection, rule: dict) -> tuple[int, str]:
    """Return (failure count, human-readable details) for one rule."""
    kind, model = rule["type"], _ident(rule["model"])

    if kind == "not_null":
        col = _ident(rule["column"])
        failures = conn.execute(f'SELECT COUNT(*) FROM "{model}" WHERE "{col}" IS NULL').fetchone()[0]
        return failures, f"{failures} NULL values in {col}"

    if kind == "unique":
        cols = [_ident(c) for c in rule["columns"]]
        group = ", ".join(f'"{c}"' for c in cols)
        failures = conn.execute(
            f'SELECT COUNT(*) FROM (SELECT {group} FROM "{model}" GROUP BY {group} HAVING COUNT(*) > 1)'
        ).fetchone()[0]
        return failures, f"{failures} duplicated key groups"

    if kind == "accepted_values":
        col = _ident(rule["column"])
        values = rule["values"]
        placeholders = ", ".join("?" for _ in values)
        failures = conn.execute(
            f'SELECT COUNT(*) FROM "{model}" WHERE "{col}" IS NULL OR "{col}" NOT IN ({placeholders})',
            values,
        ).fetchone()[0]
        return failures, f"{failures} rows outside the accepted values"

    if kind == "range":
        col = _ident(rule["column"])
        clauses, params = [], []
        if rule.get("min") is not None:
            clauses.append(f'"{col}" < ?')
            params.append(rule["min"])
        if rule.get("max") is not None:
            clauses.append(f'"{col}" > ?')
            params.append(rule["max"])
        if not clauses:
            raise ValueError(f"{rule['id']}: range needs min or max")
        failures = conn.execute(
            f'SELECT COUNT(*) FROM "{model}" WHERE "{col}" IS NOT NULL AND ({" OR ".join(clauses)})',
            params,
        ).fetchone()[0]
        return failures, f"{failures} rows outside the allowed range"

    if kind == "referential_integrity":
        col = _ident(rule["column"])
        parent = _ident(rule["parent"])
        parent_col = _ident(rule.get("parent_column", col))
        failures = conn.execute(
            f'SELECT COUNT(*) FROM "{model}" child WHERE child."{col}" IS NOT NULL '
            f'AND NOT EXISTS (SELECT 1 FROM "{parent}" parent WHERE parent."{parent_col}" = child."{col}")'
        ).fetchone()[0]
        return failures, f"{failures} orphan values in {col}"

    if kind == "freshness":
        col = _ident(rule["column"])
        limit = float(rule["max_lag_minutes"])
        if rule.get("reference_model"):
            ref_model = _ident(rule["reference_model"])
            ref_col = _ident(rule.get("reference_column", col))
            latest = conn.execute(f'SELECT MAX("{col}") FROM "{model}"').fetchone()[0]
            latest_ref = conn.execute(f'SELECT MAX("{ref_col}") FROM "{ref_model}"').fetchone()[0]
            if latest is None or latest_ref is None:
                return 1, "freshness check has no data"
            lag = conn.execute(
                "SELECT COALESCE(MAX((julianday(?) - julianday(?)) * 1440.0), 0)", (latest_ref, latest)
            ).fetchone()[0]
            return (1 if lag > limit else 0), f"warehouse lag {lag:.2f} min behind {ref_model} (limit {limit:g})"
        ref = _ident(rule["reference"])
        lag = conn.execute(
            f'SELECT COALESCE(MAX((julianday("{ref}") - julianday("{col}")) * 1440.0), 0) FROM "{model}"'
        ).fetchone()[0]
        return (1 if lag > limit else 0), f"max lag {lag:.2f} min (limit {limit:g})"

    if kind == "row_count":
        count = conn.execute(f'SELECT COUNT(*) FROM "{model}"').fetchone()[0]
        low, high = rule.get("min"), rule.get("max")
        bad = (low is not None and count < low) or (high is not None and count > high)
        return (1 if bad else 0), f"{count} rows"

    if kind == "scd2_one_current":
        key = _ident(rule["key"])
        failures = conn.execute(
            f'SELECT COUNT(*) FROM (SELECT "{key}" FROM "{model}" GROUP BY "{key}" HAVING SUM(is_current) != 1)'
        ).fetchone()[0]
        return failures, f"{failures} keys without exactly one current row"

    if kind == "scd2_no_overlap":
        key = _ident(rule["key"])
        failures = conn.execute(
            f'''SELECT COUNT(*) FROM "{model}" a JOIN "{model}" b
                ON a."{key}" = b."{key}" AND a.rowid < b.rowid
                AND a.valid_from < COALESCE(b.valid_to, '9999')
                AND b.valid_from < COALESCE(a.valid_to, '9999')'''
        ).fetchone()[0]
        return failures, f"{failures} overlapping validity intervals"

    raise ValueError(f"unknown rule type {kind!r}")


def run_dq(
    conn: sqlite3.Connection,
    rules_path: str | Path,
    run_id: str,
    now: str | None = None,
) -> dict:
    """Execute every rule, persist results, and summarise the outcome."""
    now = now or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    rules = load_rules(rules_path)
    results = []
    for rule in rules:
        failures, details = check_rule(conn, rule)
        status = "PASS" if failures == 0 else "FAIL"
        severity = rule.get("severity", "HIGH")
        conn.execute(
            "INSERT OR REPLACE INTO dq_test_results "
            "(run_id, rule_id, model, rule_type, severity, failures, status, details, checked_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (run_id, rule["id"], rule["model"], rule["type"], severity, failures, status, details, now),
        )
        results.append(
            {"rule_id": rule["id"], "model": rule["model"], "severity": severity,
             "status": status, "failures": failures, "details": details}
        )
    conn.commit()
    failed = [r for r in results if r["status"] == "FAIL"]
    return {
        "total": len(results),
        "passed": len(results) - len(failed),
        "failed": len(failed),
        "critical_failed": sum(1 for r in failed if r["severity"] == "CRITICAL"),
        "results": results,
    }
