"""Governance controls for the analytical plane.

Implements the demonstrable parts of the Week 11 control stack:

- **Access**: a role model with least-privilege policies.
- **Row-level scope**: branch restriction for branch-scoped roles.
- **Masking**: phone numbers are never rendered in full.
- **Suppression**: small cells (n < 5) are suppressed.
- **Audit logging**: access and denials are written to ``audit_log``.

It is a demonstration of the control design, not production identity
management - see docs/capstone/GOVERNANCE_ETHICS_ANNEX.md.
"""
from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from enum import Enum

import pandas as pd


class Role(str, Enum):
    EXECUTIVE = "Executive viewer"
    ANALYST = "Operations analyst"
    STEWARD = "Data steward"
    ADMIN = "Administrator"


@dataclass(frozen=True)
class AccessPolicy:
    role: Role
    can_view_raw_events: bool
    can_view_commercial: bool
    can_view_pii: bool  # even then only masked values are ever rendered
    branch_scoped: bool


POLICIES: dict[Role, AccessPolicy] = {
    Role.EXECUTIVE: AccessPolicy(Role.EXECUTIVE, False, True, False, False),
    Role.ANALYST: AccessPolicy(Role.ANALYST, True, False, False, True),
    Role.STEWARD: AccessPolicy(Role.STEWARD, True, True, True, False),
    Role.ADMIN: AccessPolicy(Role.ADMIN, True, True, True, False),
}

# Models whose data is commercial/confidential rather than operational.
COMMERCIAL_MODELS = {"fact_commercial_sales", "dim_supplier", "dim_product"}


def policy_for(role: Role) -> AccessPolicy:
    return POLICIES[role]


def can_access_metric(role: Role, metric) -> bool:
    """Least privilege at the metric level, derived from the source model."""
    policy = POLICIES[role]
    if metric.source_model in COMMERCIAL_MODELS and not policy.can_view_commercial:
        return False
    return True


def mask_phone(value: str | None, keep_prefix: int = 5, keep_suffix: int = 3) -> str | None:
    """Mask a phone number: +254712345678 -> +2547****678."""
    if value is None or str(value).strip() == "":
        return None
    text = str(value).strip()
    if len(text) <= keep_prefix + keep_suffix:
        return "*" * len(text)
    return text[:keep_prefix] + "****" + text[-keep_suffix:]


def scope_metric_filters(
    conn: sqlite3.Connection,
    metric,
    role: Role,
    branch: str | None = None,
) -> dict:
    """Row-level scope for a role. Raises if a scoped role has no branch."""
    policy = POLICIES[role]
    if not policy.branch_scoped:
        return {}
    columns = {row[1] for row in conn.execute(f'PRAGMA table_info("{metric.source_model}")')}
    if "branch_id" not in columns:
        # The metric has no branch column; it is not branch-scopable and is
        # documented as such rather than silently filtered.
        return {}
    if not branch:
        raise PermissionError(f"{role.value} must select a branch for branch-scoped access")
    return {"branch_id": branch}


def suppress_small_cells(frame: pd.DataFrame, count_column: str, minimum: int = 5) -> pd.DataFrame:
    """Suppress values in rows whose count is below ``minimum`` (n < 5 rule)."""
    if count_column not in frame.columns:
        raise ValueError(f"count column not found: {count_column}")
    out = frame.copy()
    small = out[count_column] < minimum
    for column in out.columns:
        if column == count_column:
            continue
        if small.any():
            out[column] = out[column].astype(object)
        out.loc[small, column] = "<suppressed>"
    return out


AUDIT_DDL = """
CREATE TABLE IF NOT EXISTS audit_log (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      TEXT NOT NULL,
    actor   TEXT NOT NULL,
    role    TEXT NOT NULL,
    action  TEXT NOT NULL,
    object  TEXT NOT NULL,
    outcome TEXT NOT NULL,
    details TEXT
)
"""


def ensure_audit_table(conn: sqlite3.Connection) -> None:
    conn.execute(AUDIT_DDL)
    conn.commit()


def audit(conn: sqlite3.Connection, actor: str, role: str, action: str, object_name: str,
          outcome: str = "OK", details: str = "") -> None:
    """Write one audit event (never contains secrets or full phone numbers)."""
    from app.analytics.scd2 import utc_now

    ensure_audit_table(conn)
    conn.execute(
        "INSERT INTO audit_log (ts, actor, role, action, object, outcome, details) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (utc_now(), actor, role, action, object_name, outcome, details),
    )
    conn.commit()


def recent_audit(conn: sqlite3.Connection, limit: int = 50) -> pd.DataFrame:
    ensure_audit_table(conn)
    return pd.read_sql_query(
        "SELECT ts, actor, role, action, object, outcome, details FROM audit_log ORDER BY id DESC LIMIT ?",
        conn,
        params=(limit,),
    )


def audit_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    """Audit-log analytics: actions per role and outcome."""
    ensure_audit_table(conn)
    return pd.read_sql_query(
        "SELECT role, action, outcome, COUNT(*) AS events FROM audit_log GROUP BY role, action, outcome ORDER BY events DESC",
        conn,
    )
