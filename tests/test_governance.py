"""Tests for the governance controls: roles, RLS scope, masking, suppression, audit."""
from __future__ import annotations

import sqlite3
from types import SimpleNamespace

import pandas as pd
import pytest

from app.analytics import governance as gov
from app.analytics import metrics as mt
from tests.analytics_helpers import prepare_workspace


def test_mask_phone():
    assert gov.mask_phone("+254712345678") == "+2547****678"
    assert gov.mask_phone(None) is None
    assert gov.mask_phone("") is None
    assert gov.mask_phone("123") == "***"


def test_role_policies():
    assert gov.policy_for(gov.Role.ANALYST).branch_scoped
    assert not gov.policy_for(gov.Role.EXECUTIVE).branch_scoped
    assert gov.policy_for(gov.Role.STEWARD).can_view_commercial
    assert not gov.policy_for(gov.Role.ANALYST).can_view_commercial


def test_metric_least_privilege():
    catalogue = mt.load_metrics()
    commercial = catalogue["M-14"]
    operational = catalogue["M-02"]
    assert gov.can_access_metric(gov.Role.EXECUTIVE, commercial)
    assert not gov.can_access_metric(gov.Role.ANALYST, commercial)
    assert gov.can_access_metric(gov.Role.STEWARD, commercial)
    assert gov.can_access_metric(gov.Role.ANALYST, operational)


def test_branch_scope_requires_a_branch():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (branch_id TEXT)")
    metric = SimpleNamespace(source_model="t")
    with pytest.raises(PermissionError):
        gov.scope_metric_filters(conn, metric, gov.Role.ANALYST)
    assert gov.scope_metric_filters(conn, metric, gov.Role.ANALYST, "BR-NBO") == {"branch_id": "BR-NBO"}
    assert gov.scope_metric_filters(conn, metric, gov.Role.EXECUTIVE) == {}
    conn.close()


def test_branch_scope_unsupported_metric_is_not_silently_filtered():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE t (x TEXT)")
    metric = SimpleNamespace(source_model="t")
    assert gov.scope_metric_filters(conn, metric, gov.Role.ANALYST, "BR-NBO") == {}
    conn.close()


def test_suppress_small_cells():
    frame = pd.DataFrame({"group": ["a", "b"], "readings": [3, 10], "value": [1.5, 2.5]})
    out = gov.suppress_small_cells(frame, "readings", 5)
    assert out.loc[0, "value"] == "<suppressed>"
    assert out.loc[1, "value"] == 2.5
    assert out.loc[0, "readings"] == 3
    with pytest.raises(ValueError):
        gov.suppress_small_cells(frame, "missing_column")


def test_audit_logging(tmp_path):
    conn = sqlite3.connect(tmp_path / "audit.db")
    try:
        gov.audit(conn, actor="demo", role="Data steward", action="TEST", object_name="x", details="ok")
        gov.audit(conn, actor="demo", role="Data steward", action="DENIED_TEST", object_name="y", outcome="DENIED")
        recent = gov.recent_audit(conn)
        assert len(recent) == 2
        summary = gov.audit_summary(conn)
        assert set(summary["action"]) == {"TEST", "DENIED_TEST"}
    finally:
        conn.close()


def test_notification_display_masks_recipient(tmp_path):
    from app.dashboard import data_access as da
    from app.database import db

    workspace = prepare_workspace(tmp_path)
    conn = db.connect(workspace["ops_db"])
    try:
        frame = da.notifications(conn)
    finally:
        conn.close()
    assert not frame.empty
    assert frame["recipient"].iloc[0] == "+2547****000"
    assert "+254700000000" not in " ".join(str(v) for v in frame["recipient"])
