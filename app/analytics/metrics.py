"""Governed semantic layer for the Savanna Fresh CAT 2 warehouse.

Metric definitions live in ``metrics/metrics.yml`` (YAML).  This module:

- loads and validates them,
- compiles each implemented metric to a SQL view ``metric_<id>`` in the
  analytics warehouse (so Power BI or any other BI tool can consume the same
  definitions),
- exposes a query API that both the Streamlit dashboard and tests use,
- generates the business-facing KPI dictionary from the same source.

A ratio metric is always re-aggregated from its source rows (never averaged
from an already-aggregated ratio), so querying a subset of dimensions stays
mathematically correct.

Usage::

    python -m app.analytics.metrics list
    python -m app.analytics.metrics validate
    python -m app.analytics.metrics compile
    python -m app.analytics.metrics query M-02 --dimensions room_name
    python -m app.analytics.metrics dictionary
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[2]
METRICS_PATH = PROJECT_ROOT / "metrics" / "metrics.yml"
DICTIONARY_PATH = PROJECT_ROOT / "docs" / "capstone" / "KPI_DICTIONARY.md"

IMPLEMENTED = "implemented"
PLANNED = "planned"


class MetricError(ValueError):
    """Invalid metric definition or unsupported query."""


@dataclass(frozen=True)
class Metric:
    id: str
    name: str
    description: str
    owner: str
    type: str
    status: str
    certification: str
    formula: str
    source_model: str
    grain: str
    dimensions: tuple[str, ...]
    filters: tuple[str, ...]
    target: str
    unit: str
    version: int
    deferral_reason: str

    @property
    def view_name(self) -> str:
        return "metric_" + self.id.lower().replace("-", "_")

    @property
    def is_implemented(self) -> bool:
        return self.status == IMPLEMENTED


REQUIRED_FIELDS = ("id", "name", "description", "owner", "type", "source_model", "grain", "version")


def load_metrics(path: str | Path = METRICS_PATH) -> dict[str, Metric]:
    """Load, normalise and structurally validate the metric catalogue."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    entries = data.get("metrics", [])
    metrics: dict[str, Metric] = {}
    for entry in entries:
        metric_id = entry.get("id")
        if not metric_id:
            raise MetricError("a metric is missing its id")
        if metric_id in metrics:
            raise MetricError(f"duplicate metric id: {metric_id}")
        status = entry.get("status", IMPLEMENTED)
        if status not in (IMPLEMENTED, PLANNED):
            raise MetricError(f"{metric_id}: unknown status {status!r}")
        if status == IMPLEMENTED and not entry.get("formula"):
            raise MetricError(f"{metric_id}: implemented metric needs a formula")
        if status == PLANNED and not entry.get("deferral_reason"):
            raise MetricError(f"{metric_id}: planned metric needs a deferral_reason")
        metrics[metric_id] = Metric(
            id=metric_id,
            name=entry.get("name", ""),
            description=entry.get("description", ""),
            owner=entry.get("owner", ""),
            type=entry.get("type", ""),
            status=status,
            certification=entry.get("certification", "draft"),
            formula=entry.get("formula", ""),
            source_model=entry.get("source_model", ""),
            grain=entry.get("grain", ""),
            dimensions=tuple(entry.get("dimensions", [])),
            filters=tuple(entry.get("filters", [])),
            target=entry.get("target", ""),
            unit=entry.get("unit", ""),
            version=int(entry.get("version", 1)),
            deferral_reason=entry.get("deferral_reason", ""),
        )
    if not metrics:
        raise MetricError(f"no metrics found in {path}")
    return metrics


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {row[1] for row in conn.execute(f'PRAGMA table_info("{table}")')}


def _metric_sql(metric: Metric, dimensions: list[str] | None = None,
                extra_where: list[str] | None = None) -> str:
    dimensions = dimensions or []
    dims = ", ".join(f'"{d}"' for d in dimensions)
    select = f"{dims}, {metric.formula} AS value" if dims else f"{metric.formula} AS value"
    clauses = list(metric.filters) + list(extra_where or [])
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    group = f"GROUP BY {dims}" if dims else ""
    return f'SELECT {select} FROM "{metric.source_model}" {where} {group}'


def validate_metrics(conn: sqlite3.Connection, metrics: dict[str, Metric]) -> list[str]:
    """Return a list of problems (empty when valid)."""
    problems: list[str] = []
    for metric in metrics.values():
        if not metric.is_implemented:
            continue
        exists = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type IN ('table', 'view') AND name = ?",
            (metric.source_model,),
        ).fetchone()
        if not exists:
            problems.append(f"{metric.id}: source model {metric.source_model!r} does not exist")
            continue
        columns = _columns(conn, metric.source_model)
        unknown = [d for d in metric.dimensions if d not in columns]
        if unknown:
            problems.append(f"{metric.id}: unknown dimensions {unknown}")
        try:
            conn.execute(_metric_sql(metric, list(metric.dimensions)) + " LIMIT 0")
        except sqlite3.Error as exc:
            problems.append(f"{metric.id}: formula does not compile ({exc})")
    return problems


def compile_metrics(conn: sqlite3.Connection, metrics: dict[str, Metric] | None = None) -> list[str]:
    """Create (or replace) one SQL view per implemented metric. Returns view names."""
    metrics = metrics or load_metrics()
    problems = validate_metrics(conn, metrics)
    if problems:
        raise MetricError("; ".join(problems))
    created = []
    for metric in metrics.values():
        if not metric.is_implemented:
            continue
        conn.execute(f'DROP VIEW IF EXISTS "{metric.view_name}"')
        conn.execute(
            f'CREATE VIEW "{metric.view_name}" AS ' + _metric_sql(metric, list(metric.dimensions))
        )
        created.append(metric.view_name)
    conn.commit()
    return created


def default_analytics_db() -> Path:
    from app.common.config import get_settings

    return get_settings().db_path.parent / "analytics.db"


def connect(db_path: str | Path | None = None, readonly: bool = True) -> sqlite3.Connection:
    path = Path(db_path) if db_path else default_analytics_db()
    if not path.exists():
        raise MetricError(f"analytics database not found: {path}")
    if readonly:
        conn = sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def query(
    metric_id: str,
    dimensions: list[str] | None = None,
    filters: dict | None = None,
    conn: sqlite3.Connection | None = None,
    metrics: dict[str, Metric] | None = None,
) -> pd.DataFrame:
    """Query a metric, grouped by any subset of its declared dimensions."""
    metrics = metrics or load_metrics()
    if metric_id not in metrics:
        raise MetricError(f"unknown metric: {metric_id}")
    metric = metrics[metric_id]
    if not metric.is_implemented:
        raise MetricError(f"{metric_id} is planned, not implemented: {metric.deferral_reason}")

    dimensions = list(dimensions or [])
    unknown = [d for d in dimensions if d not in metric.dimensions]
    if unknown:
        raise MetricError(f"{metric_id}: dimensions not declared: {unknown}")

    own_connection = conn is None
    conn = conn or connect()
    try:
        clauses: list[str] = []
        params: list = []
        if filters:
            columns = _columns(conn, metric.source_model)
            for column, value in filters.items():
                if column not in columns:
                    raise MetricError(f"{metric_id}: unknown filter column {column!r}")
                if isinstance(value, (list, tuple, set)):
                    values = list(value)
                    if not values:
                        clauses.append("1 = 0")
                        continue
                    clauses.append(f'"{column}" IN ({", ".join("?" for _ in values)})')
                    params.extend(values)
                else:
                    clauses.append(f'"{column}" = ?')
                    params.append(value)
        sql = _metric_sql(metric, dimensions, clauses)
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        if own_connection:
            conn.close()


def render_dictionary(metrics: dict[str, Metric] | None = None) -> str:
    """Business-facing KPI dictionary generated from the catalogue."""
    metrics = metrics or load_metrics()
    implemented = [m for m in metrics.values() if m.is_implemented]
    planned = [m for m in metrics.values() if not m.is_implemented]
    lines = [
        "# KPI Dictionary - Savanna Fresh CAT 2",
        "",
        "Generated from `metrics/metrics.yml` (`python -m app.analytics.metrics dictionary`).",
        "Do not edit by hand. Every certified metric is reconciled to its underlying facts by the test suite.",
        "",
        "## Certified metrics",
        "",
        "| ID | KPI | Definition | Formula (SQL aggregate) | Grain | Dimensions | Owner | Target |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for m in implemented:
        lines.append(
            f"| {m.id} | {m.name} | {m.description} | `{m.formula}` | {m.grain} | "
            f"{', '.join(m.dimensions) or '-'} | {m.owner} | {m.target} |"
        )
    lines += ["", "## Planned metrics (not yet computable)", "",
              "| ID | KPI | Why planned |", "|---|---|---|"]
    for m in planned:
        lines.append(f"| {m.id} | {m.name} | {m.deferral_reason} |")
    lines += [
        "",
        "## Notes",
        "",
        "- Ratio metrics are always re-aggregated from source rows, never averaged from pre-aggregated ratios.",
        "- Gross Profit is deliberately defined twice: Commercial (Revenue − COGS) and Finance "
        "(Revenue − COGS − Logistics − Spoilage). The difference between them is exactly the two cost lines.",
        "- All commercial values come from SYNTHETIC reference data and are not Savanna Fresh actuals.",
        "",
    ]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="app.analytics.metrics", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list")
    sub.add_parser("validate")
    compile_parser = sub.add_parser("compile")
    compile_parser.add_argument("--analytics-db", default=None)
    query_parser = sub.add_parser("query")
    query_parser.add_argument("metric")
    query_parser.add_argument("--dimensions", nargs="*", default=None)
    query_parser.add_argument("--analytics-db", default=None)
    dictionary_parser = sub.add_parser("dictionary")
    dictionary_parser.add_argument("--out", default=str(DICTIONARY_PATH))
    args = parser.parse_args(argv)

    metrics = load_metrics()
    if args.command == "list":
        for m in metrics.values():
            flag = m.status if m.is_implemented else f"planned ({m.deferral_reason})"
            print(f"{m.id:6s} {m.name:32s} {flag}")
        return 0
    if args.command == "validate":
        conn = connect(args.analytics_db if hasattr(args, "analytics_db") else None)
        try:
            problems = validate_metrics(conn, metrics)
        finally:
            conn.close()
        print("valid" if not problems else "\n".join(problems))
        return 0 if not problems else 1
    if args.command == "compile":
        conn = connect(getattr(args, "analytics_db", None), readonly=False)
        try:
            views = compile_metrics(conn, metrics)
        finally:
            conn.close()
        print(f"compiled {len(views)} metric views: {', '.join(views)}")
        return 0
    if args.command == "query":
        frame = query(args.metric, dimensions=args.dimensions,
                      conn=connect(getattr(args, "analytics_db", None)), metrics=metrics)
        print(frame.to_string(index=False))
        return 0
    if args.command == "dictionary":
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(render_dictionary(metrics), encoding="utf-8")
        print(f"KPI dictionary written: {out}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
