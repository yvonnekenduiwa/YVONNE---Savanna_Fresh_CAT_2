"""Event contract for cold-chain temperature readings.

Events travel as JSON over Kafka. The producer emits them; the stream
processor validates every field before the event is persisted. Invalid
events are rejected with a reason and never enter the aggregate tables.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from app.common.timeutil import fmt_ts, now_utc, parse_ts

REQUIRED_FIELDS = ("event_id", "event_time", "sensor_id", "temperature_celsius")

KNOWN_EVENT_TYPES = {
    "NORMAL",
    "GRADUAL_RISE",
    "SUDDEN_BREACH",
    "SUSTAINED_BREACH",
    "RECOVERY",
    "DUPLICATE",
    "OUT_OF_ORDER",
    "LATE",
    "INVALID",
}

# Plausible physical range for a refrigerated cold chain. Anything outside is
# treated as a malformed reading rather than a real temperature.
MIN_PLAUSIBLE_C = -40.0
MAX_PLAUSIBLE_C = 60.0

# A reading timestamped further than this into the future is rejected.
MAX_FUTURE_SKEW = timedelta(minutes=10)


class EventValidationError(ValueError):
    """Raised when an event payload does not satisfy the contract."""


@dataclass(frozen=True)
class SensorEvent:
    event_id: str
    event_time: str  # fixed-width UTC ISO string
    sensor_id: str
    temperature_celsius: float
    ingestion_time: str
    storage_room_id: str | None
    branch_id: str | None
    humidity_percentage: float | None
    event_type: str
    is_simulated: bool
    mode: str  # live | backfill
    raw: dict[str, Any]


def _require_str(payload: dict, name: str) -> str:
    value = payload.get(name)
    if not isinstance(value, str) or not value.strip():
        raise EventValidationError(f"missing or non-string field: {name}")
    return value.strip()


def validate_event(payload: Any, *, reference_time=None) -> SensorEvent:
    """Validate a decoded JSON payload and return a normalised SensorEvent."""
    if not isinstance(payload, dict):
        raise EventValidationError("payload is not a JSON object")

    for name in REQUIRED_FIELDS:
        if name not in payload or payload[name] in (None, ""):
            raise EventValidationError(f"missing required field: {name}")

    event_id = _require_str(payload, "event_id")
    sensor_id = _require_str(payload, "sensor_id")

    temp_raw = payload.get("temperature_celsius")
    if isinstance(temp_raw, bool) or not isinstance(temp_raw, (int, float)):
        raise EventValidationError(f"temperature_celsius is not numeric: {temp_raw!r}")
    temperature = float(temp_raw)
    if not (MIN_PLAUSIBLE_C <= temperature <= MAX_PLAUSIBLE_C):
        raise EventValidationError(f"temperature_celsius out of plausible range: {temperature}")

    try:
        event_dt = parse_ts(payload.get("event_time"))
    except (ValueError, TypeError) as exc:
        raise EventValidationError(f"invalid event_time: {payload.get('event_time')!r}") from exc
    reference = reference_time or now_utc()
    if event_dt > reference + MAX_FUTURE_SKEW:
        raise EventValidationError(f"event_time is in the future: {event_dt.isoformat()}")

    humidity = payload.get("humidity_percentage")
    if humidity is not None:
        if isinstance(humidity, bool) or not isinstance(humidity, (int, float)):
            raise EventValidationError(f"humidity_percentage is not numeric: {humidity!r}")
        humidity = float(humidity)
        if not (0.0 <= humidity <= 100.0):
            raise EventValidationError(f"humidity_percentage out of range: {humidity}")

    ingestion = payload.get("ingestion_time")
    try:
        ingestion_iso = fmt_ts(ingestion) if ingestion else fmt_ts(reference)
    except (ValueError, TypeError):
        ingestion_iso = fmt_ts(reference)

    event_type = str(payload.get("event_type") or "NORMAL").upper()
    if event_type not in KNOWN_EVENT_TYPES:
        event_type = "UNKNOWN"

    return SensorEvent(
        event_id=event_id,
        event_time=fmt_ts(event_dt),
        sensor_id=sensor_id,
        temperature_celsius=temperature,
        ingestion_time=ingestion_iso,
        storage_room_id=(str(payload["storage_room_id"]).strip() if payload.get("storage_room_id") else None),
        branch_id=(str(payload["branch_id"]).strip() if payload.get("branch_id") else None),
        humidity_percentage=humidity,
        event_type=event_type,
        is_simulated=bool(payload.get("is_simulated", True)),
        mode=str(payload.get("mode") or "live").lower(),
        raw=payload,
    )
