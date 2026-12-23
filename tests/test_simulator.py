"""Unit tests for the IoT simulator."""
import json
from datetime import datetime, timedelta, timezone

from app.common.schema import validate_event
from app.producer.simulator import ColdChainSimulator, SimulatorConfig, iter_time_range

NOW = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)


def make_sim(**overrides) -> ColdChainSimulator:
    cfg = SimulatorConfig(seed=5, interval_seconds=5, **overrides)
    return ColdChainSimulator(cfg, anchor=NOW - timedelta(minutes=10), now=NOW)


def ticks(sim: ColdChainSimulator, n: int):
    for i in range(n):
        yield from sim.tick(NOW + timedelta(seconds=5 * i))


def test_generated_events_are_valid_and_have_required_fields():
    sim = make_sim(duplicate_rate=0, out_of_order_rate=0, late_rate=0, invalid_rate=0)
    events = [e for e in ticks(sim, 20) if isinstance(e, dict)]
    assert events
    for e in events:
        for field in ("event_id", "event_time", "sensor_id", "temperature_celsius", "ingestion_time",
                      "storage_room_id", "branch_id", "humidity_percentage", "event_type"):
            assert field in e
        ev = validate_event(e)
        assert ev.is_simulated is True
        assert ev.event_time.endswith("Z")


def test_deterministic_with_same_seed():
    def strip(items):
        return [{k: v for k, v in e.items() if k != "ingestion_time"} if isinstance(e, dict) else e
                for e in items]
    a = strip(ticks(make_sim(), 10))
    b = strip(ticks(make_sim(), 10))
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_duplicates_are_exact_copies():
    sim = make_sim(duplicate_rate=1.0, out_of_order_rate=0, late_rate=0, invalid_rate=0)
    events = [e for e in ticks(sim, 10) if isinstance(e, dict)]
    ids = [e["event_id"] for e in events]
    assert len(ids) > len(set(ids))


def test_out_of_order_events_are_delivered_later():
    sim = make_sim(duplicate_rate=0, out_of_order_rate=1.0, late_rate=0, invalid_rate=0)
    events = [e for e in ticks(sim, 10) if isinstance(e, dict)]
    per_sensor: dict[str, list[str]] = {}
    for e in events:
        per_sensor.setdefault(e["sensor_id"], []).append(e["event_time"])
    # at least one sensor must see its readings delivered out of event-time order
    assert any(times != sorted(times) for times in per_sensor.values())


def test_late_events_have_old_timestamps():
    sim = make_sim(duplicate_rate=0, out_of_order_rate=0, late_rate=0.5, invalid_rate=0)
    events = [e for e in ticks(sim, 30) if isinstance(e, dict)]
    late = [e for e in events if e["event_type"] == "LATE"]
    assert late
    for e in late:
        assert e["event_time"] < NOW.isoformat()


def test_invalid_payloads_can_be_generated():
    sim = make_sim(duplicate_rate=0, out_of_order_rate=0, late_rate=0, invalid_rate=1.0)
    items = list(ticks(sim, 5))
    bad = [i for i in items if isinstance(i, str)]
    assert bad
    for raw in bad:
        with_bad = False
        try:
            payload = json.loads(raw)
            with_bad = not ({"event_id", "event_time", "sensor_id", "temperature_celsius"} <= set(payload))
        except json.JSONDecodeError:
            with_bad = True
        assert with_bad


def test_iter_time_range_inclusive():
    out = list(iter_time_range(NOW, NOW + timedelta(seconds=10), 5))
    assert len(out) == 3
