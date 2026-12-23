"""Tests for the governed semantic layer (metric catalogue, compiler and API)."""
from __future__ import annotations

import pytest

from app.analytics import metrics as mt
from app.analytics.build import build
from tests.analytics_helpers import RULE_CONFIG, prepare_workspace


@pytest.fixture(scope="module")
def warehouse(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("metrics")
    workspace = prepare_workspace(tmp)
    summary = build(
        ops_db=workspace["ops_db"],
        analytics_db=workspace["analytics_db"],
        reference_dir=workspace["reference_dir"],
        snapshot_dir=workspace["snapshot_dir"],
        rule_config=RULE_CONFIG,
        quiet=True,
    )
    assert summary["status"] == "SUCCESS"
    conn = mt.connect(workspace["analytics_db"], readonly=False)
    try:
        mt.compile_metrics(conn)
    finally:
        conn.close()
    return workspace


def open_conn(warehouse):
    return mt.connect(warehouse["analytics_db"])


def test_catalogue_loads_and_is_valid(warehouse):
    metrics = mt.load_metrics()
    assert len(metrics) >= 15
    assert any(m.status == "planned" for m in metrics.values())
    conn = open_conn(warehouse)
    try:
        assert mt.validate_metrics(conn, metrics) == []
    finally:
        conn.close()


def test_every_implemented_metric_has_a_view(warehouse):
    conn = open_conn(warehouse)
    try:
        views = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'view'")}
        for metric in mt.load_metrics().values():
            if metric.is_implemented:
                assert metric.view_name in views, metric.id
    finally:
        conn.close()


def test_unknown_dimension_is_rejected(warehouse):
    conn = open_conn(warehouse)
    try:
        with pytest.raises(mt.MetricError):
            mt.query("M-02", dimensions=["event_id"], conn=conn)
    finally:
        conn.close()


def test_unknown_filter_column_is_rejected(warehouse):
    conn = open_conn(warehouse)
    try:
        with pytest.raises(mt.MetricError):
            mt.query("M-02", filters={"no_such_column": 1}, conn=conn)
    finally:
        conn.close()


def test_planned_metric_cannot_be_queried(warehouse):
    conn = open_conn(warehouse)
    try:
        with pytest.raises(mt.MetricError):
            mt.query("M-08", conn=conn)
    finally:
        conn.close()


def test_metric_reconciliation_to_facts(warehouse):
    """Each certified metric must equal an independent calculation of the same definition."""
    conn = open_conn(warehouse)
    try:
        # M-02 compliance
        expected = conn.execute(
            "SELECT 100.0 * SUM(in_range_minutes) / SUM(monitored_minutes) FROM mart_room_health_daily"
        ).fetchone()[0]
        assert float(mt.query("M-02", conn=conn).iloc[0]["value"]) == pytest.approx(expected)

        # M-04 confirmed incidents
        expected = conn.execute("SELECT COUNT(*) FROM fact_incident WHERE is_confirmed = 1").fetchone()[0]
        assert float(mt.query("M-04", conn=conn).iloc[0]["value"]) == expected

        # M-11 late rate
        expected = conn.execute("SELECT 100.0 * SUM(is_late) / COUNT(*) FROM stg_events").fetchone()[0]
        assert float(mt.query("M-11", conn=conn).iloc[0]["value"]) == pytest.approx(expected)

        # M-19 detection latency
        expected = conn.execute(
            "SELECT AVG((julianday(confirmed_at) - julianday(started_at)) * 1440.0) "
            "FROM fact_incident WHERE is_confirmed = 1"
        ).fetchone()[0]
        assert float(mt.query("M-19", conn=conn).iloc[0]["value"]) == pytest.approx(expected)

        # M-06 MTTA from the acknowledgement record (2 minutes in the fixture)
        expected = conn.execute(
            "SELECT AVG((julianday(acknowledged_at) - julianday(confirmed_at)) * 1440.0) "
            "FROM fact_incident WHERE acknowledged_at IS NOT NULL AND confirmed_at IS NOT NULL"
        ).fetchone()[0]
        assert float(mt.query("M-06", conn=conn).iloc[0]["value"]) == pytest.approx(expected)
        assert float(mt.query("M-06", conn=conn).iloc[0]["value"]) == pytest.approx(2.0)
    finally:
        conn.close()


def test_gross_profit_bridge(warehouse):
    """Finance = Commercial - logistics - spoilage, exactly."""
    conn = open_conn(warehouse)
    try:
        commercial = float(mt.query("M-14", conn=conn).iloc[0]["value"])
        finance = float(mt.query("M-15", conn=conn).iloc[0]["value"])
        costs = conn.execute(
            "SELECT SUM(logistics_cost_allocated) + SUM(spoilage_value) FROM fact_commercial_sales"
        ).fetchone()[0]
        assert commercial - finance == pytest.approx(costs)
    finally:
        conn.close()


def test_dimension_subset_reaggregates_from_source(warehouse):
    """A ratio queried by a subset of dimensions is re-aggregated, never averaged."""
    conn = open_conn(warehouse)
    try:
        per_room = mt.query("M-02", dimensions=["room_name"], conn=conn)
        assert not per_room.empty
        assert per_room["value"].between(0, 100).all()
        # Weighted re-aggregation of the same numbers must equal the overall ratio.
        weighted = conn.execute(
            "SELECT 100.0 * SUM(in_range_minutes) / SUM(monitored_minutes) "
            "FROM mart_room_health_daily GROUP BY room_name"
        ).fetchall()
        assert sorted(round(r[0], 6) for r in weighted) == sorted(round(v, 6) for v in per_room["value"])
    finally:
        conn.close()


def test_branch_filter_is_applied(warehouse):
    conn = open_conn(warehouse)
    try:
        all_rows = mt.query("M-02", dimensions=["room_name"], conn=conn)
        filtered = mt.query("M-02", dimensions=["room_name"], filters={"branch_id": "BR-NBO"}, conn=conn)
        assert 0 < len(filtered) < len(all_rows)
    finally:
        conn.close()


def test_kpi_dictionary_covers_every_metric():
    metrics = mt.load_metrics()
    text = mt.render_dictionary(metrics)
    for metric in metrics.values():
        assert metric.id in text
