"""Time helpers.

All timestamps are stored in SQLite as fixed-width UTC ISO-8601 strings
(``YYYY-MM-DDTHH:MM:SS.ffffffZ``) so that lexicographic ordering equals
chronological ordering. Events on the wire may use any ISO-8601 form
(including the Nairobi +03:00 offset); they are normalised on ingestion.
"""
from __future__ import annotations

from datetime import datetime, timezone

UTC_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"


def parse_ts(value: str | datetime) -> datetime:
    """Parse an ISO-8601 string (or datetime) into an aware UTC datetime."""
    if isinstance(value, datetime):
        dt = value
    else:
        s = str(value).strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def fmt_ts(value: str | datetime) -> str:
    """Format as the fixed-width UTC string used throughout the database."""
    return parse_ts(value).strftime(UTC_FORMAT) + "Z"


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return fmt_ts(now_utc())


def seconds_between(a: str | datetime, b: str | datetime) -> float:
    return (parse_ts(b) - parse_ts(a)).total_seconds()


def millis_between(a: str | datetime, b: str | datetime) -> float:
    return seconds_between(a, b) * 1000.0


def nairobi_iso(value: str | datetime) -> str:
    """Human-readable Nairobi local time for display."""
    dt = parse_ts(value)
    from datetime import timedelta

    local = dt.astimezone(timezone(timedelta(hours=3)))
    return local.strftime("%Y-%m-%d %H:%M:%S") + " EAT"
