"""Unit tests for the event-time tumbling-window engine."""
from datetime import datetime, timedelta, timezone

import pytest

from app.processing.windows import (
    TumblingWindowEngine,
    window_id_for,
    window_start_for,
)

T0 = datetime(2026, 1, 1, 8, 0, 0, tzinfo=timezone.utc)


def engine(**kwargs) -> TumblingWindowEngine:
    defaults = dict(window_seconds=300, allowed_out_of_orderness_seconds=120)
    defaults.update(kwargs)
    return TumblingWindowEngine(**defaults)


def ev(e: TumblingWindowEngine, event_id: str, seconds: float, temp: float, sensor="S1", room="R1"):
    return e.on_event(event_id=event_id, sensor_id=sensor, storage_room_id=room,
                      event_time=T0 + timedelta(seconds=seconds), temperature=temp)


def test_window_alignment():
    assert window_start_for(T0 + timedelta(seconds=0), 300) == T0
    assert window_start_for(T0 + timedelta(seconds=299), 300) == T0
    assert window_start_for(T0 + timedelta(seconds=300), 300) == T0 + timedelta(seconds=300)
    assert window_id_for("S1", T0).startswith("S1:")


def test_aggregate_avg_min_max_count():
    e = engine()
    assert ev(e, "a", 10, 4.0).kind == "processed"
    assert ev(e, "b", 20, 6.0).kind == "processed"
    out = ev(e, "c", 30, 5.0)
    assert out.kind == "processed"
    # watermark = 30 - 120 = -90s -> window not closed yet
    assert out.emitted == []

    # An event at 430s advances the watermark to 310s >= window end (300s)
    out = ev(e, "d", 430, 3.0)
    assert len(out.emitted) == 1
    agg = out.emitted[0]
    assert agg.count == 3
    assert agg.avg_temp == pytest.approx(5.0)
    assert agg.min_temp == 4.0
    assert agg.max_temp == 6.0


def test_out_of_order_within_lateness_is_included():
    e = engine()
    ev(e, "a", 100, 5.0)
    ev(e, "b", 220, 7.0)      # watermark 100s - window still open
    # event at 60s arrives out of order, before the window closed: included
    out = ev(e, "c", 60, 9.0)
    assert out.kind == "processed"
    out = ev(e, "d", 500, 2.0)  # watermark 380 -> window [0,300) closes
    agg = out.emitted[0]
    assert agg.count == 3
    assert agg.max_temp == 9.0


def test_late_event_after_close_is_recorded_not_aggregated():
    e = engine()
    ev(e, "a", 10, 5.0)
    ev(e, "b", 400, 5.0)       # watermark 280 >= 300? no: 280 < 300
    out = ev(e, "c", 430, 5.0)  # watermark 310 -> window closes
    assert len(out.emitted) == 1

    late = ev(e, "late", 20, 9.5)   # belongs to the closed window
    assert late.kind == "late"
    assert late.emitted == []
    assert "after window close" in (late.reason or "")


def test_duplicate_event_id_dropped():
    e = engine()
    ev(e, "a", 10, 5.0)
    dup = ev(e, "a", 10, 5.0)
    assert dup.kind == "duplicate"


def test_sensors_are_independent():
    e = engine()
    ev(e, "a1", 10, 5.0, sensor="S1")
    ev(e, "b1", 10, 5.0, sensor="S2")
    out = ev(e, "a2", 500, 5.0, sensor="S1")  # only closes S1's window
    assert len(out.emitted) == 1
    assert out.emitted[0].sensor_id == "S1"


def test_restore_rebuilds_state_without_emitting():
    e = engine()
    e.mark_emitted("S1", T0)
    e.restore(sensor_id="S1", storage_room_id="R1", event_time=T0 + timedelta(seconds=320), temperature=4.0)
    e.restore(sensor_id="S1", storage_room_id="R1", event_time=T0 + timedelta(seconds=330), temperature=6.0)
    assert e.open_window_count == 1
    # the already-emitted window is never reopened
    out = ev(e, "x", 140, 5.0)  # in the emitted window -> late
    assert out.kind == "late"


def test_empty_window_never_emitted():
    e = engine()
    ev(e, "a", 10, 5.0)
    ev(e, "b", 2000, 5.0)
    # the second event's window eventually closes, but no empty windows appear
    for w in e.open_windows():
        assert w.count > 0
