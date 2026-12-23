"""Simulated Savanna Fresh cold-chain IoT sensor fleet.

The simulator generates realistic temperature readings for the fictional
fleet in ``app.common.fleet``. Readings are clearly marked ``is_simulated``.
It can inject the messy realities of field IoT:

* duplicate deliveries (same event_id sent twice),
* out-of-order delivery (events held back and released later),
* late-arriving events (new readings timestamped in the past),
* invalid payloads (missing fields / impossible values).

Scripted storylines (``scenario=mixed``) keep the demo self-explanatory:

* ROOM-NKR-01: sustained breach (> 8 C for well over 5 minutes) -> SMS alert.
* ROOM-NBO-02: short excursion (< 5 minutes) -> incident but NO alert.
* ROOM-MSA-01: brief spike -> NO alert.
"""
from __future__ import annotations

import math
import random
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from app.common import fleet
from app.common.timeutil import parse_ts

BREACH_THRESHOLD = 8.0


@dataclass
class SimulatorConfig:
    scenario: str = "mixed"           # mixed | normal | breach
    interval_seconds: float = 5.0     # one reading per sensor every N simulated seconds
    seed: int = 42
    duplicate_rate: float = 0.02
    out_of_order_rate: float = 0.04
    late_rate: float = 0.01
    invalid_rate: float = 0.01
    mode: str = "backfill"            # backfill | live | burst


def _cycle_phase(t: float, cycle: int) -> float:
    return t % cycle


def _nkr_breach(t_epoch: float, anchor: float) -> float | None:
    """Sustained breach storyline for ROOM-NKR-01 (15-minute cycle).

    Phase 0-4 min normal, 4-5 min fast ramp through the threshold,
    5-13 min plateau well above 8 C, 13-14 min recovery.
    """
    p = _cycle_phase(t_epoch - anchor, 900)
    if p < 240:
        return None
    if p < 300:
        return 6.8 + (10.6 - 6.8) * ((p - 240) / 60)
    if p < 780:
        return 10.6
    if p < 840:
        return 10.6 - (10.6 - 4.8) * ((p - 780) / 60)
    return None


def _nbo02_excursion(t_epoch: float, anchor: float) -> float | None:
    """Short excursion for ROOM-NBO-02: above 8 C for under 5 minutes."""
    p = _cycle_phase(t_epoch - anchor, 600)
    if 180 <= p < 330:
        return 5.0 + (9.4 - 5.0) * min(1.0, (p - 180) / 90)
    if 330 <= p < 420:
        return 9.4 - (9.4 - 4.6) * ((p - 330) / 90)
    return None


def _msa_spike(t_epoch: float, anchor: float) -> float | None:
    """One-minute spike for ROOM-MSA-01 - never sustained enough to alert."""
    p = _cycle_phase(t_epoch - anchor, 420)
    if 300 <= p < 360:
        return 9.6
    return None


def temperature_for(sensor_id: str, t_epoch: float, rng: random.Random, scenario: str,
                    anchor: float) -> float:
    sensor = fleet.SENSOR_BY_ID[sensor_id]
    room = fleet.ROOM_BY_ID[sensor.storage_room_id]
    base = (room.target_min_c + room.target_max_c) / 2.0
    # slow drift + noise so charts look like a real sensor, not a constant
    stable = sum(ord(ch) for ch in sensor_id)
    drift = 0.55 * math.sin(2 * math.pi * t_epoch / 600.0 + stable % 7)
    noise = rng.gauss(0.0, 0.18)

    target = None
    if scenario in ("mixed", "breach"):
        if room.storage_room_id == "ROOM-NKR-01":
            target = _nkr_breach(t_epoch, anchor)
        elif room.storage_room_id == "ROOM-NBO-02" and scenario == "mixed":
            target = _nbo02_excursion(t_epoch, anchor)
        elif room.storage_room_id == "ROOM-MSA-01" and scenario == "mixed":
            target = _msa_spike(t_epoch, anchor)

    if target is not None:
        return round(target + noise * 0.4, 2)
    return round(base + drift + noise, 2)


def _event_type(previous: float | None, current: float) -> str:
    if current > BREACH_THRESHOLD:
        if previous is None or previous <= BREACH_THRESHOLD:
            return "SUDDEN_BREACH"
        return "SUSTAINED_BREACH"
    if previous is not None and previous > BREACH_THRESHOLD:
        return "RECOVERY"
    if previous is not None and current > previous + 0.4:
        return "GRADUAL_RISE"
    return "NORMAL"


class ColdChainSimulator:
    """Generates events for a simulated time range, in event-time order per tick."""

    def __init__(self, config: SimulatorConfig, *, anchor: datetime | None = None,
                 now: datetime | None = None):
        self.config = config
        self.rng = random.Random(config.seed)
        now = now or datetime.now(timezone.utc)
        # Anchor the storylines so that at 'now' the demo is mid-breach.
        self.anchor = (anchor or (now - timedelta(minutes=10))).timestamp()
        self._previous: dict[str, float | None] = {s.sensor_id: None for s in fleet.SENSORS}
        self._hold: list[tuple[int, dict]] = []   # (release_tick, event) for out-of-order delivery
        self._tick_no = 0
        self._last_valid: dict | None = None
        self._seq = 0

    def _new_event(self, sensor_id: str, event_dt: datetime, temperature: float) -> dict:
        sensor = fleet.SENSOR_BY_ID[sensor_id]
        room = fleet.ROOM_BY_ID[sensor.storage_room_id]
        self._seq += 1
        prev = self._previous[sensor_id]
        self._previous[sensor_id] = temperature
        return {
            "event_id": str(uuid.UUID(int=self.rng.getrandbits(128))),
            "event_time": event_dt.isoformat(timespec="milliseconds"),
            "ingestion_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "sensor_id": sensor_id,
            "storage_room_id": room.storage_room_id,
            "branch_id": room.branch_id,
            "temperature_celsius": temperature,
            "humidity_percentage": round(self.rng.uniform(45, 75), 1),
            "event_type": _event_type(prev, temperature),
            "sequence": self._seq,
            "is_simulated": True,
            "schema_version": "1.0",
            "mode": self.config.mode,
        }

    def tick(self, tick_dt: datetime) -> list[dict | str]:
        """One simulated instant: a reading for every sensor plus injected disorder."""
        t_epoch = tick_dt.timestamp()
        self._tick_no += 1
        out: list[dict | str] = []
        for sensor in fleet.SENSORS:
            temp = temperature_for(sensor.sensor_id, t_epoch, self.rng, self.config.scenario, self.anchor)
            ev = self._new_event(sensor.sensor_id, tick_dt, temp)

            r = self.rng.random()
            if r < self.config.out_of_order_rate:
                # deliver this event 1-3 ticks later, after newer events of the same sensor
                self._hold.append((self._tick_no + self.rng.randint(1, 3), ev))
                ev = None
            elif r < self.config.out_of_order_rate + self.config.late_rate:
                # a brand-new reading stamped 6-10 minutes in the past
                late_dt = tick_dt - timedelta(seconds=self.rng.uniform(360, 600))
                late_temp = temperature_for(sensor.sensor_id, late_dt.timestamp(), self.rng,
                                            self.config.scenario, self.anchor)
                late = self._new_event(sensor.sensor_id, late_dt, late_temp)
                late["event_type"] = "LATE"
                out.append(late)

            if ev is not None:
                out.append(ev)
                self._last_valid = ev
                if self.rng.random() < self.config.duplicate_rate:
                    out.append(dict(ev))  # exact duplicate: same event_id

        # release held events after this tick's fresh ones -> genuine out-of-order delivery
        due = [h for h in self._hold if h[0] <= self._tick_no]
        self._hold = [h for h in self._hold if h[0] > self._tick_no]
        out.extend(ev for _, ev in due)

        if self.rng.random() < self.config.invalid_rate:
            out.append(self._invalid_payload(tick_dt))
        return out

    def _invalid_payload(self, tick_dt: datetime) -> str:
        kind = self.rng.choice(["missing_sensor", "bad_temperature", "not_json"])
        base = {
            "event_id": str(uuid.uuid4()),
            "event_time": tick_dt.isoformat(timespec="milliseconds"),
        }
        if kind == "missing_sensor":
            base["temperature_celsius"] = 5.0
            import json
            return json.dumps(base)
        if kind == "bad_temperature":
            base.update({"sensor_id": "CR-M118", "temperature_celsius": "very cold"})
            import json
            return json.dumps(base)
        return "this is not json {"


def iter_time_range(start: datetime, end: datetime, step_seconds: float):
    t = start
    while t <= end:
        yield t
        t = t + timedelta(seconds=step_seconds)


def parse_anchor(value: str | None) -> datetime | None:
    return parse_ts(value) if value else None
