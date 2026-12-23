"""Unit tests for the sustained-breach detector."""
from datetime import datetime, timedelta, timezone

from app.processing.breach import BreachDetector

T0 = datetime(2026, 1, 1, 8, 0, 0, tzinfo=timezone.utc)


def ts(seconds: float) -> datetime:
    return T0 + timedelta(seconds=seconds)


def detector() -> BreachDetector:
    return BreachDetector(threshold_c=8.0, sustain_seconds=300)


def test_normal_reading_no_incident():
    d = detector()
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=4.0)
    assert a.kind == "normal"
    assert d.active("R1") is None


def test_single_reading_above_threshold_opens_but_no_alert():
    d = detector()
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    assert a.kind == "opened"
    assert d.active("R1").confirmed is False


def test_breach_shorter_than_five_minutes_resolves_without_alert():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(120), temperature=9.0)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(180), temperature=5.0)
    assert a.kind == "resolved"
    assert a.was_confirmed is False
    assert a.breach_seconds == 120


def test_breach_sustained_five_minutes_confirms_exactly_once():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(299), temperature=9.0)
    assert a.kind == "updated"
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(300), temperature=9.1)
    assert a.kind == "confirmed"
    # continuing breach never confirms twice
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(420), temperature=9.5)
    assert a.kind == "updated"


def test_recovery_after_confirmed_breach():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(310), temperature=9.0)
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(400), temperature=9.0)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(401), temperature=4.0)
    assert a.kind == "resolved"
    assert a.was_confirmed is True
    assert a.breach_seconds == 400
    assert d.active("R1") is None


def test_out_of_order_recovery_does_not_close_incident():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(200), temperature=9.0)
    # recovery reading older than the latest breach reading cannot prove recovery
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(50), temperature=4.0)
    assert a.kind == "ignored"
    assert d.active("R1") is not None


def test_hysteresis_band_does_not_resolve():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(60), temperature=7.8)
    assert a.kind == "ignored"
    assert d.active("R1") is not None
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(90), temperature=7.4)
    assert a.kind == "resolved"


def test_exactly_threshold_is_not_a_breach():
    d = detector()
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.0)
    assert a.kind == "normal"
    assert d.active("R1") is None


def test_duplicate_readings_do_not_double_confirm():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=8.5)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(300), temperature=9.0)
    assert a.kind == "confirmed"
    # same timestamp repeated (duplicate delivery)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(300), temperature=9.0)
    assert a.kind == "ignored"


def test_reading_older_than_watermark_does_not_open_incident():
    d = detector()
    d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(600), temperature=5.0)
    a = d.on_reading(storage_room_id="R1", sensor_id="S1", event_time=ts(0), temperature=9.5)
    assert a.kind == "ignored"
    assert d.active("R1") is None
