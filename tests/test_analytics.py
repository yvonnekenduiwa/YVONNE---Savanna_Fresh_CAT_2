"""Tests for the analytical ELT build, the star schema and the SCD2 dimensions.

A small but complete operational fixture database is built once per module;
every assertion runs against the real ELT code and the real SQL models.
"""
from __future__ import annotations

import hashlib
import sqlite3

import pytest

from app.analytics import source
from app.analytics.build import DQ_RULES_PATH, MODELS_DIR, _selection, build
from app.analytics.dq import check_rule
from app.analytics.models import ModelError, discover, resolve_order
from tests.analytics_helpers import RULE_CONFIG, add_supplier_version, prepare_workspace

META_TABLES = {"analytics_build_runs", "dq_test_results", "reconciliation_results",
               "analytics_build_state", "ref_provenance"}  # ref_provenance carries load timestamps


def content_hash(db_path) -> str:
    """Hash of every data table (run metadata excluded) - proves idempotency."""
    conn = sqlite3.connect(db_path)
    digest = hashlib.sha256()
    try:
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
        for table in tables:
            if table in META_TABLES or table.startswith("sqlite_"):
                continue
            digest.update(table.encode())
            # Sort rows: content identity, not physical row order.
            rows = sorted(repr(tuple(row)) for row in conn.execute(f'SELECT * FROM "{table}"'))
            for row in rows:
                digest.update(row.encode())
    finally:
        conn.close()
    return digest.hexdigest()


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("analytics")
    workspace = prepare_workspace(tmp)
    summary = build(
        ops_db=workspace["ops_db"],
        analytics_db=workspace["analytics_db"],
        reference_dir=workspace["reference_dir"],
        snapshot_dir=workspace["snapshot_dir"],
        rule_config=RULE_CONFIG,
        quiet=True,
    )
    assert summary["status"] == "SUCCESS", summary
    return workspace, summary


# ---------------------------------------------------------------- DAG and configuration

def test_model_count_and_dag_order():
    models = discover(MODELS_DIR)
    order = resolve_order(models)
    assert len(order) == 38
    seen = set()
    for model in order:
        assert all(ref in seen for ref in model.refs), model.name
        seen.add(model.name)


def test_dependency_cycle_is_detected(tmp_path):
    layer = tmp_path / "gold"
    layer.mkdir()
    (layer / "a.sql").write_text("SELECT * FROM b", encoding="utf-8")
    (layer / "b.sql").write_text("SELECT * FROM a", encoding="utf-8")
    models = discover(tmp_path)
    with pytest.raises(ModelError):
        resolve_order(models)


def test_scd2_requires_tracked_columns(tmp_path):
    layer = tmp_path / "gold"
    layer.mkdir()
    (layer / "x.sql").write_text(
        "-- materialization: scd2\n-- natural_key: id\nSELECT 1 AS id", encoding="utf-8")
    with pytest.raises(ModelError):
        discover(tmp_path)


def test_selection_includes_dependencies():
    models = discover(MODELS_DIR)
    order = resolve_order(models)
    selected = [m.name for m in _selection(models, order, ["dim_supplier"])]
    assert "dim_supplier" in selected
    assert "stg_suppliers" in selected
    assert "fact_temperature_event" not in selected


# ---------------------------------------------------------------- Build and source integrity

def test_build_succeeds_and_operational_db_is_unchanged(built):
    workspace, summary = built
    assert summary["status"] == "SUCCESS"
    assert source.fingerprint(workspace["ops_db"]) == workspace["fingerprint"]


def test_bronze_counts_match_operational_source(built):
    workspace, _ = built
    ops = sqlite3.connect(workspace["ops_db"])
    ana = sqlite3.connect(workspace["analytics_db"])
    try:
        for table in ("raw_events", "window_aggregates", "incidents", "notifications",
                      "latency_measurements", "rejected_events", "duplicate_events", "late_events"):
            expected = ops.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            actual = ana.execute(f"SELECT COUNT(*) FROM brz_{table}").fetchone()[0]
            assert expected == actual, table
    finally:
        ops.close()
        ana.close()


def test_facts_reference_dimensions(built):
    workspace, _ = built
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM fact_temperature_event WHERE storage_room_key IS NULL OR sensor_key IS NULL OR date_key IS NULL"
        ).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM fact_temperature_event").fetchone()[0] == 3
    finally:
        conn.close()


def test_scd2_supplier_history(built):
    workspace, _ = built
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        versions = conn.execute(
            "SELECT version, valid_from, valid_to, is_current, certification FROM dim_supplier "
            "WHERE supplier_id = 'SUP-03' ORDER BY version").fetchall()
        assert len(versions) == 2
        assert versions[0][3] == 0 and versions[0][2] == "2026-07-01"
        assert versions[1][3] == 1 and versions[1][4] == "Organic Certified"
        assert conn.execute(
            "SELECT COUNT(*) FROM (SELECT supplier_id FROM dim_supplier GROUP BY supplier_id HAVING SUM(is_current) != 1)"
        ).fetchone()[0] == 0
    finally:
        conn.close()


def test_scd2_change_creates_new_version(tmp_path):
    workspace = prepare_workspace(tmp_path)
    build(ops_db=workspace["ops_db"], analytics_db=workspace["analytics_db"],
          reference_dir=workspace["reference_dir"], snapshot_dir=workspace["snapshot_dir"],
          rule_config=RULE_CONFIG, quiet=True)
    add_supplier_version(workspace["reference_dir"])
    summary = build(ops_db=workspace["ops_db"], analytics_db=workspace["analytics_db"],
                    reference_dir=workspace["reference_dir"], snapshot_dir=workspace["snapshot_dir"],
                    rule_config=RULE_CONFIG, quiet=True)
    assert summary["status"] == "SUCCESS"
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        rows = conn.execute(
            "SELECT version, valid_from, valid_to, is_current, certification FROM dim_supplier "
            "WHERE supplier_id = 'SUP-01' ORDER BY version").fetchall()
        assert len(rows) == 2
        assert rows[0][3] == 0 and rows[0][2] == "2026-12-01"
        assert rows[1][3] == 1 and rows[1][4] == "Premium Certified"
    finally:
        conn.close()


def test_build_is_idempotent(built):
    workspace, _ = built
    before = content_hash(workspace["analytics_db"])
    summary = build(ops_db=workspace["ops_db"], analytics_db=workspace["analytics_db"],
                    reference_dir=workspace["reference_dir"], snapshot_dir=workspace["snapshot_dir"],
                    rule_config=RULE_CONFIG, quiet=True)
    assert summary["status"] == "SUCCESS"
    assert content_hash(workspace["analytics_db"]) == before


# ---------------------------------------------------------------- Governance and data labelling

def test_notification_recipient_is_masked(built):
    workspace, _ = built
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        masked = conn.execute("SELECT recipient_masked FROM fact_notification").fetchall()
        assert masked and all("+254700000000" not in (row[0] or "") for row in masked)
    finally:
        conn.close()


def test_reference_data_is_labelled_synthetic(built):
    workspace, _ = built
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        labels = [r[0] for r in conn.execute("SELECT label FROM ref_provenance")]
        assert labels and all("SYNTHETIC" in label for label in labels)
    finally:
        conn.close()


# ---------------------------------------------------------------- Data quality and reconciliation

def test_dq_rules_all_pass(built):
    _, summary = built
    assert summary["dq"]["failed"] == 0, [r for r in summary["dq"]["results"] if r["status"] == "FAIL"]


def test_reconciliation_has_no_failures(built):
    _, summary = built
    assert summary["reconciliation"]["failed"] == 0
    assert summary["reconciliation"]["total"] == 24


def test_late_events_are_a_subset_of_accepted(built):
    workspace, _ = built
    conn = sqlite3.connect(workspace["analytics_db"])
    try:
        late = conn.execute("SELECT COUNT(*) FROM brz_late_events").fetchone()[0]
        accepted = conn.execute("SELECT COUNT(*) FROM brz_raw_events").fetchone()[0]
        orphans = conn.execute(
            "SELECT COUNT(*) FROM brz_late_events l WHERE NOT EXISTS "
            "(SELECT 1 FROM brz_raw_events r WHERE r.event_id = l.event_id)").fetchone()[0]
        assert late <= accepted and orphans == 0
    finally:
        conn.close()


def test_dq_rule_detects_corruption():
    conn = sqlite3.connect(":memory:")
    try:
        conn.execute("CREATE TABLE m (id INTEGER, v REAL)")
        conn.executemany("INSERT INTO m VALUES (?, ?)", [(1, None), (2, 5.0)])
        failures, _ = check_rule(conn, {"id": "X", "model": "m", "type": "not_null", "column": "v"})
        assert failures == 1
    finally:
        conn.close()


def test_critical_dq_failure_marks_build_failed(tmp_path):
    workspace = prepare_workspace(tmp_path)
    rules = tmp_path / "bad_rules.yml"
    rules.write_text(
        "rules:\n"
        "  - id: DQ-999\n"
        "    model: fact_temperature_event\n"
        "    type: range\n"
        "    column: temperature_celsius\n"
        "    min: 100\n"
        "    severity: CRITICAL\n",
        encoding="utf-8",
    )
    summary = build(ops_db=workspace["ops_db"], analytics_db=workspace["analytics_db"],
                    reference_dir=workspace["reference_dir"], snapshot_dir=workspace["snapshot_dir"],
                    dq_rules_path=rules, rule_config=RULE_CONFIG, quiet=True)
    assert summary["dq"]["critical_failed"] == 1
    assert summary["status"] == "FAILED"


def test_dq_rules_file_is_valid():
    from app.analytics.dq import load_rules
    rules = load_rules(DQ_RULES_PATH)
    assert len(rules) >= 30
    assert len({r["id"] for r in rules}) == len(rules)
