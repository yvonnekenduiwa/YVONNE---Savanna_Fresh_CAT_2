"""Sustained temperature-breach detector.

Business rule (Week 9 lab): **an alert is raised only when a storage room's
temperature stays above 8 °C for at least five minutes of event time.**

Precise definition used here
----------------------------
An *incident* opens on the first reading with ``temperature > 8.0`` (strictly
above; exactly 8.0 is acceptable). While readings keep exceeding the
threshold, the incident tracks the latest breach reading time and the peak
temperature. It is **confirmed** once

    last_breach_at - started_at >= 300 seconds

using event timestamps only. Confirmation triggers exactly one notification.
A reading at or below the threshold whose event time is not older than the
latest breach reading **resolves** the incident. A breach shorter than five
minutes therefore closes without an alert. To keep sensor noise around 8 C
from fragmenting one real breach into many short incidents, recovery is only
declared at or below ``threshold - 0.5 C`` (hysteresis); readings inside that
band are ignored for state transitions. The alert rule itself is unchanged:
strictly above 8.0 C for five minutes.

Readings that arrive out of order are ignored for state transitions when
they are older than the latest breach reading; they can still raise the peak.
Because sensors report every few seconds, a five-minute span with no normal
reading implies the room was continuously above the threshold; that
inference is documented as a limitation.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta

from app.common.timeutil import parse_ts


@dataclass
class BreachState:
    incident_id: str
    storage_room_id: str
    sensor_id: str
    started_at: datetime
    last_breach_at: datetime
    peak_temperature: float
    confirmed: bool = False

    def duration_seconds(self) -> float:
        return (self.last_breach_at - self.started_at).total_seconds()


@dataclass
class BreachAction:
    kind: str  # opened | updated | confirmed | resolved | normal | ignored
    state: BreachState | None = None
    resolved_at: datetime | None = None
    breach_seconds: float | None = None
    was_confirmed: bool = False
    peak_temperature: float | None = None
    reason: str | None = None


def incident_id_for(storage_room_id: str, started_at: datetime) -> str:
    return f"INC-{storage_room_id}-{started_at.strftime('%Y%m%dT%H%M%S')}"


class BreachDetector:
    def __init__(self, *, threshold_c: float = 8.0, sustain_seconds: int = 300,
                 recovery_margin_c: float = 0.5, max_lateness_seconds: int = 120):
        self.threshold = float(threshold_c)
        self.sustain = float(sustain_seconds)
        # Hysteresis: a reading between (threshold - margin, threshold] neither
        # extends the breach nor resolves it, so sensor noise around 8 C cannot
        # fragment one real breach into many short incidents.
        self.recovery_margin = float(recovery_margin_c)
        # Readings older than (latest seen event time - max_lateness) are ignored
        # for breach state, the same policy the window engine applies.
        self.max_lateness = timedelta(seconds=int(max_lateness_seconds))
        self._active: dict[str, BreachState] = {}
        self._last_seen: dict[str, datetime] = {}

    def observe_watermark(self, storage_room_id: str, event_time: str | datetime) -> None:
        t = parse_ts(event_time)
        current = self._last_seen.get(storage_room_id)
        if current is None or t > current:
            self._last_seen[storage_room_id] = t

    def active(self, storage_room_id: str) -> BreachState | None:
        return self._active.get(storage_room_id)

    def restore(self, state: BreachState) -> None:
        """Reload an open incident after a consumer restart."""
        self._active[state.storage_room_id] = state
        self.observe_watermark(state.storage_room_id, state.last_breach_at)

    def on_reading(self, *, storage_room_id: str, sensor_id: str, event_time: str | datetime,
                   temperature: float) -> BreachAction:
        t = parse_ts(event_time)
        last_seen = self._last_seen.get(storage_room_id)
        if last_seen is not None and t < last_seen - self.max_lateness:
            return BreachAction(kind="ignored", state=self._active.get(storage_room_id),
                                reason="older than room watermark")
        self.observe_watermark(storage_room_id, t)
        state = self._active.get(storage_room_id)

        if temperature > self.threshold:
            if state is None:
                state = BreachState(
                    incident_id=incident_id_for(storage_room_id, t),
                    storage_room_id=storage_room_id,
                    sensor_id=sensor_id,
                    started_at=t,
                    last_breach_at=t,
                    peak_temperature=temperature,
                )
                self._active[storage_room_id] = state
                return BreachAction(kind="opened", state=state, peak_temperature=temperature)

            if t < state.started_at:
                # Very old breach reading for a later incident: ignore.
                return BreachAction(kind="ignored", state=state, reason="older than incident start")

            state.peak_temperature = max(state.peak_temperature, temperature)
            if t <= state.last_breach_at:
                return BreachAction(kind="ignored", state=state, reason="out-of-order breach reading")

            state.last_breach_at = t
            if not state.confirmed and state.duration_seconds() >= self.sustain:
                state.confirmed = True
                return BreachAction(kind="confirmed", state=state,
                                    breach_seconds=state.duration_seconds(),
                                    peak_temperature=state.peak_temperature)
            return BreachAction(kind="updated", state=state, peak_temperature=state.peak_temperature)

        # Temperature is back within range.
        if state is None:
            return BreachAction(kind="normal")

        if temperature > self.threshold - self.recovery_margin:
            # Hysteresis band (e.g. 7.5-8.0 C): neither a breach nor a recovery.
            return BreachAction(kind="ignored", state=state, reason="within recovery hysteresis band")

        if t < state.last_breach_at:
            # Out-of-order recovery reading older than the latest breach reading:
            # it cannot prove the room recovered after the breach.
            return BreachAction(kind="ignored", state=state, reason="recovery older than last breach reading")

        del self._active[storage_room_id]
        return BreachAction(kind="resolved", state=state, resolved_at=t,
                            breach_seconds=state.duration_seconds(),
                            was_confirmed=state.confirmed,
                            peak_temperature=state.peak_temperature)
