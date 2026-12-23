"""Event-time tumbling-window engine with watermark-based late handling.

Semantics (documented policy, implemented below):

* Windows are **tumbling** windows of ``window_seconds`` (default 300 s)
  assigned by **event time**, ``window_start = floor(event_time / size) * size``.
* Per sensor, the **watermark** is ``max_event_time_seen - allowed_out_of_orderness``.
  It estimates that no event older than the watermark will arrive any more.
* A window ``[start, end)`` is **emitted (closed)** once ``watermark >= end``.
  Events that arrive before that point are included in the aggregate even if
  they are out of order - this is the point of event-time processing.
* An event that arrives after its window was emitted is **late**: it is
  recorded (and counted on the closed window) but is **not merged into the
  already-published aggregate**. Aggregates are immutable once emitted; the
  late-event count documents how many readings were excluded.
* Duplicate ``event_id`` values are dropped before any of the above.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta

from app.common.timeutil import parse_ts

EPOCH = datetime(1970, 1, 1)


def window_start_for(event_time: datetime, window_seconds: int) -> datetime:
    """Floor an event time to the start of its tumbling window (epoch-aligned)."""
    epoch = event_time.timestamp()
    floored = (epoch // window_seconds) * window_seconds
    return datetime.fromtimestamp(floored, tz=event_time.tzinfo)


def window_id_for(sensor_id: str, window_start: datetime) -> str:
    return f"{sensor_id}:{window_start.strftime('%Y%m%dT%H%M%S')}"


@dataclass
class WindowAggregate:
    window_id: str
    sensor_id: str
    storage_room_id: str
    window_start: datetime
    window_end: datetime
    count: int = 0
    total: float = 0.0
    min_temp: float = float("inf")
    max_temp: float = float("-inf")
    late_events: int = 0

    def add(self, temperature: float) -> None:
        self.count += 1
        self.total += temperature
        self.min_temp = min(self.min_temp, temperature)
        self.max_temp = max(self.max_temp, temperature)

    @property
    def avg_temp(self) -> float:
        return self.total / self.count if self.count else 0.0


@dataclass
class EventOutcome:
    kind: str  # processed | duplicate | late
    window_start: datetime | None = None
    window_end: datetime | None = None
    emitted: list[WindowAggregate] = field(default_factory=list)
    watermark: datetime | None = None
    reason: str | None = None


class TumblingWindowEngine:
    def __init__(self, *, window_seconds: int = 300, allowed_out_of_orderness_seconds: int = 120,
                 max_dedup_entries: int = 200_000):
        self.window_seconds = int(window_seconds)
        self.allowed_ooo = timedelta(seconds=int(allowed_out_of_orderness_seconds))
        self._windows: dict[tuple[str, datetime], WindowAggregate] = {}
        self._max_event_time: dict[str, datetime] = {}
        self._watermark: dict[str, datetime] = {}
        self._emitted: set[tuple[str, datetime]] = set()
        self._seen_ids: dict[str, None] = {}  # insertion-ordered set
        self._max_dedup = max_dedup_entries

    # -- restore -----------------------------------------------------------
    def mark_emitted(self, sensor_id: str, window_start: datetime) -> None:
        self._emitted.add((sensor_id, window_start))

    def restore(self, *, sensor_id: str, storage_room_id: str, event_time: datetime, temperature: float) -> None:
        """Rebuild in-memory state after a restart without emitting anything."""
        ws = window_start_for(event_time, self.window_seconds)
        key = (sensor_id, ws)
        agg = self._windows.get(key)
        if agg is None:
            agg = WindowAggregate(
                window_id=window_id_for(sensor_id, ws), sensor_id=sensor_id,
                storage_room_id=storage_room_id, window_start=ws,
                window_end=ws + timedelta(seconds=self.window_seconds),
            )
            self._windows[key] = agg
        agg.add(temperature)
        self._advance_max(sensor_id, event_time)

    def _advance_max(self, sensor_id: str, event_time: datetime) -> None:
        current = self._max_event_time.get(sensor_id)
        if current is None or event_time > current:
            self._max_event_time[sensor_id] = event_time
            self._watermark[sensor_id] = event_time - self.allowed_ooo

    def watermark(self, sensor_id: str) -> datetime | None:
        return self._watermark.get(sensor_id)

    # -- main entry point ---------------------------------------------------
    def on_event(self, *, event_id: str, sensor_id: str, storage_room_id: str,
                 event_time: datetime, temperature: float) -> EventOutcome:
        if event_id in self._seen_ids:
            return EventOutcome(kind="duplicate", reason="event_id already processed")
        self._remember(event_id)

        ws = window_start_for(event_time, self.window_seconds)
        we = ws + timedelta(seconds=self.window_seconds)
        key = (sensor_id, ws)

        wm = self._watermark.get(sensor_id)
        if key in self._emitted or (wm is not None and we <= wm):
            # Window already published: record as late, never restate.
            self.mark_emitted(sensor_id, ws)
            return EventOutcome(kind="late", window_start=ws, window_end=we,
                                watermark=wm, reason="arrived after window close")

        agg = self._windows.get(key)
        if agg is None:
            agg = WindowAggregate(
                window_id=window_id_for(sensor_id, ws), sensor_id=sensor_id,
                storage_room_id=storage_room_id, window_start=ws, window_end=we,
            )
            self._windows[key] = agg
        agg.add(temperature)
        self._advance_max(sensor_id, event_time)

        return EventOutcome(kind="processed", window_start=ws, window_end=we,
                            emitted=self._close_ready(sensor_id), watermark=self._watermark.get(sensor_id))

    def _close_ready(self, sensor_id: str) -> list[WindowAggregate]:
        wm = self._watermark.get(sensor_id)
        if wm is None:
            return []
        closed = [key for key, agg in self._windows.items()
                  if key[0] == sensor_id and agg.window_end <= wm]
        emitted = []
        for key in sorted(closed, key=lambda k: k[1]):
            agg = self._windows.pop(key)
            self._emitted.add(key)
            emitted.append(agg)
        return emitted

    def _remember(self, event_id: str) -> None:
        self._seen_ids[event_id] = None
        if len(self._seen_ids) > self._max_dedup:
            # drop the oldest entries (dict preserves insertion order)
            for _ in range(len(self._seen_ids) - self._max_dedup):
                self._seen_ids.pop(next(iter(self._seen_ids)))

    # -- introspection ------------------------------------------------------
    @property
    def open_window_count(self) -> int:
        return len(self._windows)

    def open_windows(self) -> list[WindowAggregate]:
        return list(self._windows.values())

    def drain(self) -> list[WindowAggregate]:
        """Close all remaining windows (graceful shutdown / end of stream)."""
        keys = sorted(self._windows, key=lambda k: (k[1], k[0]))
        emitted = []
        for key in keys:
            agg = self._windows.pop(key)
            self._emitted.add(key)
            emitted.append(agg)
        return emitted
