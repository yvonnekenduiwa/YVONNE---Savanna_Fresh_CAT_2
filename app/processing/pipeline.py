"""Stream processor: Kafka events -> validation -> windows/breach -> SQLite + output topics.

This is the single place where stream semantics live. It is deliberately
independent from the Kafka consumer loop so it can be unit-tested by feeding
records directly.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import timedelta

from app.alerts.notifier import NotificationService
from app.common import fleet
from app.database import db
from app.common.config import Settings, get_settings
from app.common.logging_setup import setup_logging
from app.common.schema import EventValidationError, validate_event
from app.common.timeutil import fmt_ts, now_iso, now_utc, parse_ts
from app.processing.breach import BreachDetector, BreachState
from app.processing.windows import TumblingWindowEngine, WindowAggregate

RESTORE_LOOKBACK = timedelta(minutes=30)


class NullSink:
    """No-op output sink (used in tests)."""

    def send(self, topic: str, key: str | None, value: dict) -> None:
        return None


@dataclass
class ProcessResult:
    kind: str  # processed | duplicate | late | rejected
    event_id: str | None = None
    windows_emitted: int = 0
    breach_actions: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class ProcessorStats:
    processed: int = 0
    duplicates: int = 0
    late: int = 0
    rejected: int = 0
    windows_emitted: int = 0
    incidents_opened: int = 0
    incidents_confirmed: int = 0
    incidents_resolved: int = 0
    notifications_sent: int = 0
    errors: int = 0

    def as_dict(self) -> dict:
        return dict(self.__dict__)


class StreamProcessor:
    def __init__(self, *, conn, settings: Settings | None = None, sink=None,
                 notifier: NotificationService | None = None, logger=None):
        self.settings = settings or get_settings()
        self.conn = conn
        self.sink = sink or NullSink()
        self.notifier = notifier or NotificationService(self.settings)
        self.logger = logger or setup_logging("consumer", console=False)
        self.stats = ProcessorStats()

        self.windows = TumblingWindowEngine(
            window_seconds=self.settings.window_seconds,
            allowed_out_of_orderness_seconds=self.settings.allowed_out_of_orderness_seconds,
        )
        self.breach = BreachDetector(
            threshold_c=self.settings.temperature_threshold_c,
            sustain_seconds=self.settings.breach_sustain_seconds,
        )
        self._restore_state()

    # ------------------------------------------------------------------
    # Restart recovery: rebuild in-memory state from the database.
    # ------------------------------------------------------------------
    def _restore_state(self) -> None:
        cutoff = fmt_ts(now_utc() - RESTORE_LOOKBACK)
        emitted = self.conn.execute(
            "SELECT sensor_id, window_start FROM window_aggregates WHERE window_start >= ?", (cutoff,)
        ).fetchall()
        for row in emitted:
            self.windows.mark_emitted(row["sensor_id"], parse_ts(row["window_start"]))

        recent = self.conn.execute(
            "SELECT sensor_id, storage_room_id, event_time, temperature_celsius FROM raw_events "
            "WHERE event_time >= ? ORDER BY event_time ASC", (cutoff,)
        ).fetchall()
        for row in recent:
            self.windows.restore(
                sensor_id=row["sensor_id"], storage_room_id=row["storage_room_id"],
                event_time=parse_ts(row["event_time"]), temperature=float(row["temperature_celsius"]),
            )
        # Breach detection uses the same watermark policy, so seed it with the
        # latest event time per room to avoid reopening incidents from old data.
        latest_by_room = self.conn.execute(
            "SELECT storage_room_id, MAX(event_time) AS max_t FROM raw_events "
            "WHERE event_time >= ? GROUP BY storage_room_id", (cutoff,)
        ).fetchall()
        for row in latest_by_room:
            self.breach.observe_watermark(row["storage_room_id"], row["max_t"])

        open_incidents = self.conn.execute("SELECT * FROM incidents WHERE status != 'RESOLVED'").fetchall()
        for row in open_incidents:
            self.breach.restore(BreachState(
                incident_id=row["incident_id"], storage_room_id=row["storage_room_id"],
                sensor_id=row["sensor_id"], started_at=parse_ts(row["started_at"]),
                last_breach_at=parse_ts(row["last_breach_at"]),
                peak_temperature=float(row["peak_temperature"]), confirmed=row["status"] == "CONFIRMED",
            ))
        if emitted or recent or open_incidents:
            self.logger.info("Restored state: %d emitted windows, %d recent events, %d open incidents",
                             len(emitted), len(recent), len(open_incidents))

    # ------------------------------------------------------------------
    def finalize(self) -> int:
        """Close remaining windows at shutdown. Returns the number emitted."""
        emitted = 0
        for agg in self.windows.drain():
            if agg.count:
                self._persist_window(agg)
                emitted += 1
        return emitted

    # ------------------------------------------------------------------
    # Record processing
    # ------------------------------------------------------------------
    def process_record(self, *, raw_value: bytes | str | None, partition: int | None = None,
                       offset: int | None = None) -> ProcessResult:
        received_time = now_iso()
        processing_time = now_iso()
        if raw_value is None:
            return ProcessResult(kind="rejected", error="empty message")
        text = raw_value.decode("utf-8", errors="replace") if isinstance(raw_value, bytes) else str(raw_value)

        try:
            payload = json.loads(text)
        except json.JSONDecodeError as exc:
            db.record_rejected(self.conn, f"invalid JSON: {exc}", text)
            self.stats.rejected += 1
            return ProcessResult(kind="rejected", error=f"invalid JSON: {exc}")

        try:
            ev = validate_event(payload)
        except EventValidationError as exc:
            db.record_rejected(self.conn, str(exc), text)
            self.stats.rejected += 1
            return ProcessResult(kind="rejected", error=str(exc))

        room = fleet.room_for_sensor(ev.sensor_id)
        storage_room_id = room.storage_room_id if room else ev.storage_room_id
        branch_id = room.branch_id if room else ev.branch_id
        if not storage_room_id or not branch_id:
            error = f"unknown sensor {ev.sensor_id} and no room/branch in payload"
            db.record_rejected(self.conn, error, text)
            self.stats.rejected += 1
            return ProcessResult(kind="rejected", event_id=ev.event_id, error=error)

        inserted = db.insert_raw_event(
            self.conn, ev, received_time=received_time, partition=partition, offset=offset,
            storage_room_id=storage_room_id, branch_id=branch_id,
        )
        if not inserted:
            db.record_duplicate(self.conn, ev.event_id, partition=partition, offset=offset)
            self.stats.duplicates += 1
            return ProcessResult(kind="duplicate", event_id=ev.event_id)

        db.record_latency(
            self.conn, event_id=ev.event_id, event_time=ev.event_time,
            ingestion_time=ev.ingestion_time, processing_time=processing_time,
            db_write_time=now_iso(), mode=ev.mode,
        )
        self.stats.processed += 1

        event_dt = parse_ts(ev.event_time)
        outcome = self.windows.on_event(
            event_id=ev.event_id, sensor_id=ev.sensor_id, storage_room_id=storage_room_id,
            event_time=event_dt, temperature=ev.temperature_celsius,
        )
        result = ProcessResult(kind=outcome.kind, event_id=ev.event_id)

        if outcome.kind == "late":
            ws = fmt_ts(outcome.window_start) if outcome.window_start else ""
            db.record_late_event(
                self.conn, event_id=ev.event_id, sensor_id=ev.sensor_id, event_time=ev.event_time,
                window_start=ws, reason=outcome.reason or "late",
            )
            if ws:
                self.conn.execute(
                    "UPDATE window_aggregates SET late_events = late_events + 1 "
                    "WHERE sensor_id=? AND window_start=?", (ev.sensor_id, ws),
                )
            self.stats.late += 1
            self.logger.info("Late event %s for closed window %s", ev.event_id, ws)

        for agg in outcome.emitted:
            self._persist_window(agg)
            result.windows_emitted += 1

        actions = self._handle_breach(
            storage_room_id=storage_room_id, sensor_id=ev.sensor_id,
            event_time=event_dt, temperature=ev.temperature_celsius,
        )
        result.breach_actions = actions
        return result

    # ------------------------------------------------------------------
    def _persist_window(self, agg: WindowAggregate) -> None:
        inserted = db.upsert_window(
            self.conn,
            window_id=agg.window_id, sensor_id=agg.sensor_id,
            storage_room_id=agg.storage_room_id,
            window_start=fmt_ts(agg.window_start), window_end=fmt_ts(agg.window_end),
            avg_temp=round(agg.avg_temp, 4), min_temp=round(agg.min_temp, 4),
            max_temp=round(agg.max_temp, 4), readings=agg.count, late_events=agg.late_events,
        )
        self.stats.windows_emitted += 1
        if inserted:
            self.sink.send(self.settings.topic_processed, agg.sensor_id, {
                "type": "window_aggregate",
                "window_id": agg.window_id,
                "sensor_id": agg.sensor_id,
                "storage_room_id": agg.storage_room_id,
                "window_start": fmt_ts(agg.window_start),
                "window_end": fmt_ts(agg.window_end),
                "avg_temperature": round(agg.avg_temp, 4),
                "min_temperature": round(agg.min_temp, 4),
                "max_temperature": round(agg.max_temp, 4),
                "readings": agg.count,
                "late_events": agg.late_events,
                "emitted_at": now_iso(),
            })

    def _handle_breach(self, *, storage_room_id: str, sensor_id: str,
                       event_time, temperature: float) -> list[str]:
        action = self.breach.on_reading(
            storage_room_id=storage_room_id, sensor_id=sensor_id,
            event_time=event_time, temperature=temperature,
        )
        actions: list[str] = []
        state = action.state

        if action.kind == "opened" and state:
            db.create_incident(
                self.conn, incident_id=state.incident_id, storage_room_id=storage_room_id,
                sensor_id=sensor_id, started_at=fmt_ts(state.started_at),
                peak_temperature=state.peak_temperature,
            )
            self.stats.incidents_opened += 1
            actions.append("opened")

        elif action.kind in ("updated", "ignored") and state:
            if action.kind == "updated":
                db.update_incident_progress(
                    self.conn, state.incident_id,
                    last_breach_at=fmt_ts(state.last_breach_at),
                    peak_temperature=state.peak_temperature,
                )
            actions.append(action.kind)

        elif action.kind == "confirmed" and state:
            db.update_incident_progress(
                self.conn, state.incident_id,
                last_breach_at=fmt_ts(state.last_breach_at),
                peak_temperature=state.peak_temperature,
            )
            db.confirm_incident(
                self.conn, state.incident_id,
                confirmed_at=fmt_ts(state.last_breach_at),
                breach_seconds=action.breach_seconds or 0.0,
            )
            self.stats.incidents_confirmed += 1
            incident = db.get_incident(self.conn, state.incident_id)
            notification = self.notifier.notify_incident(self.conn, incident)
            if notification.get("status") in ("SENT", "SIMULATED"):
                self.stats.notifications_sent += 1
            self.sink.send(self.settings.topic_alerts, storage_room_id, {
                "type": "breach_alert",
                "incident_id": state.incident_id,
                "storage_room_id": storage_room_id,
                "sensor_id": sensor_id,
                "started_at": fmt_ts(state.started_at),
                "confirmed_at": fmt_ts(state.last_breach_at),
                "peak_temperature": state.peak_temperature,
                "breach_seconds": action.breach_seconds,
                "threshold_c": self.settings.temperature_threshold_c,
                "sustain_seconds": self.settings.breach_sustain_seconds,
                "notification": notification,
                "emitted_at": now_iso(),
            })
            actions.append("confirmed")

        elif action.kind == "resolved" and state:
            db.resolve_incident(
                self.conn, state.incident_id,
                resolved_at=fmt_ts(action.resolved_at),
                breach_seconds=action.breach_seconds or 0.0,
                reason="temperature returned within range" if action.was_confirmed else "recovered before 5-minute confirmation",
            )
            self.stats.incidents_resolved += 1
            self.sink.send(self.settings.topic_alerts, storage_room_id, {
                "type": "breach_resolved",
                "incident_id": state.incident_id,
                "storage_room_id": storage_room_id,
                "sensor_id": sensor_id,
                "started_at": fmt_ts(state.started_at),
                "resolved_at": fmt_ts(action.resolved_at),
                "breach_seconds": action.breach_seconds,
                "was_confirmed": action.was_confirmed,
                "emitted_at": now_iso(),
            })
            actions.append("resolved")
        else:
            actions.append(action.kind)
        return actions

