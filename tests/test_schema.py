"""Unit tests for event validation."""
from datetime import datetime, timedelta, timezone

import pytest

from app.common.schema import EventValidationError, validate_event

NOW = datetime.now(timezone.utc)


def payload(**overrides):
    base = {
        "event_id": "evt-1",
        "event_time": (NOW - timedelta(seconds=30)).isoformat(),
        "sensor_id": "CR-M118",
        "temperature_celsius": 4.2,
        "ingestion_time": NOW.isoformat(),
        "storage_room_id": "ROOM-NKR-01",
        "branch_id": "BR-NKR",
        "humidity_percentage": 55.0,
        "event_type": "NORMAL",
        "is_simulated": True,
    }
    base.update(overrides)
    return base


def test_valid_event_normalises_timestamps_to_utc():
    ev = validate_event(payload())
    assert ev.event_id == "evt-1"
    assert ev.event_time.endswith("Z")
    assert ev.temperature_celsius == 4.2


def test_nairobi_offset_converted_to_utc():
    nairobi = NOW.astimezone(timezone(timedelta(hours=3)))
    ev = validate_event(payload(event_time=nairobi.isoformat()))
    from app.common.timeutil import parse_ts
    assert abs((parse_ts(ev.event_time) - parse_ts(nairobi)).total_seconds()) < 1


@pytest.mark.parametrize("missing", ["event_id", "event_time", "sensor_id", "temperature_celsius"])
def test_missing_required_field_rejected(missing):
    p = payload()
    del p[missing]
    with pytest.raises(EventValidationError):
        validate_event(p)


def test_non_numeric_temperature_rejected():
    with pytest.raises(EventValidationError):
        validate_event(payload(temperature_celsius="warm"))


def test_impossible_temperature_rejected():
    with pytest.raises(EventValidationError):
        validate_event(payload(temperature_celsius=999))


def test_bad_event_time_rejected():
    with pytest.raises(EventValidationError):
        validate_event(payload(event_time="yesterday"))


def test_future_event_time_rejected():
    with pytest.raises(EventValidationError):
        validate_event(payload(event_time=(NOW + timedelta(hours=2)).isoformat()))


def test_humidity_out_of_range_rejected():
    with pytest.raises(EventValidationError):
        validate_event(payload(humidity_percentage=140))


def test_non_object_payload_rejected():
    with pytest.raises(EventValidationError):
        validate_event([1, 2, 3])


def test_unknown_event_type_marked_unknown():
    ev = validate_event(payload(event_type="SOMETHING_NEW"))
    assert ev.event_type == "UNKNOWN"
