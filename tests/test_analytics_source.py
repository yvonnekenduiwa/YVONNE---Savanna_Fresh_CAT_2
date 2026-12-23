"""Unit tests for the analytics source layer: read-only access, fingerprints, snapshots."""
from __future__ import annotations

import sqlite3

import pytest

from app.analytics import source
from tests.analytics_helpers import prepare_workspace


def test_readonly_connection_rejects_writes(tmp_path):
    path = tmp_path / "small.db"
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE t (x INTEGER)")
    conn.commit()
    conn.close()

    ro = source.open_readonly(path)
    try:
        with pytest.raises(sqlite3.OperationalError):
            ro.execute("INSERT INTO t VALUES (1)")
    finally:
        ro.close()


def test_fingerprint_records_identity(tmp_path):
    path = tmp_path / "f.txt"
    path.write_text("hello", encoding="utf-8")
    fp = source.fingerprint(path)
    assert fp.size == 5
    assert len(fp.sha256) == 64
    assert fp.as_dict()["path"] == str(path)


def test_assert_unchanged_detects_modification(tmp_path):
    path = tmp_path / "f.txt"
    path.write_text("hello", encoding="utf-8")
    before = source.fingerprint(path)
    assert source.assert_unchanged(before, source.fingerprint(path)) is None
    path.write_text("hello world", encoding="utf-8")
    after = source.fingerprint(path)
    with pytest.raises(RuntimeError):
        source.assert_unchanged(before, after)


def test_snapshot_is_consistent_and_leaves_source_untouched(tmp_path):
    workspace = prepare_workspace(tmp_path)
    ops = workspace["ops_db"]
    before = source.fingerprint(ops)
    snapshot = source.make_snapshot(ops, tmp_path / "snapshot" / "src.db")

    src = sqlite3.connect(ops)
    snap = sqlite3.connect(snapshot)
    try:
        for table in ("raw_events", "late_events", "duplicate_events", "rejected_events", "incidents"):
            expected = src.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            actual = snap.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert expected == actual, table
    finally:
        src.close()
        snap.close()
    assert source.fingerprint(ops) == before
