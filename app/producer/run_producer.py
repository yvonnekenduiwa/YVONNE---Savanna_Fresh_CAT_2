"""CLI: publish simulated Savanna Fresh cold-chain events to Kafka.

Examples
--------
python -m app.producer.run_producer --mode backfill --backfill-minutes 12 --then-live
python -m app.producer.run_producer --mode live --interval 5
python -m app.producer.run_producer --mode burst --count 200
"""
from __future__ import annotations

import argparse
import json
import os
import time
from datetime import datetime, timedelta, timezone

from kafka import KafkaProducer
from kafka.errors import KafkaError

from app.database import db
from app.broker.admin import ensure_topics
from app.common.config import get_settings
from app.common.logging_setup import setup_logging
from app.producer.simulator import ColdChainSimulator, SimulatorConfig, iter_time_range


def build_kafka_producer(bootstrap: str) -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=bootstrap,
        acks="all",
        retries=5,
        linger_ms=20,
        key_serializer=lambda k: k.encode("utf-8") if isinstance(k, str) else k,
        value_serializer=lambda v: v if isinstance(v, bytes) else json.dumps(v, ensure_ascii=False).encode("utf-8"),
    )


class EventPublisher:
    def __init__(self, producer: KafkaProducer, topic: str):
        self.producer = producer
        self.topic = topic
        self.sent = 0
        self.failed = 0
        self.max_offsets: dict[int, int] = {}

    def _on_ack(self, metadata) -> None:
        current = self.max_offsets.get(metadata.partition, -1)
        if metadata.offset > current:
            self.max_offsets[metadata.partition] = metadata.offset

    def publish(self, event: dict | str) -> None:
        key = event.get("sensor_id") if isinstance(event, dict) else None
        try:
            future = self.producer.send(self.topic, key=key, value=event)
            future.add_callback(self._on_ack)
            self.sent += 1
        except KafkaError:
            self.failed += 1
            raise

    def flush(self) -> None:
        self.producer.flush(timeout=30)

    def offset_summary(self) -> dict[int, int]:
        """Highest acknowledged offset + 1 per partition (what the broker accepted)."""
        return {p: o + 1 for p, o in sorted(self.max_offsets.items())}


def heartbeat(conn, status: str, detail: str) -> None:
    try:
        db.heartbeat(conn, "producer", status, detail, pid=os.getpid())
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def run_backfill(pub: EventPublisher, sim: ColdChainSimulator, minutes: float):
    now = datetime.now(timezone.utc)
    start = now - timedelta(minutes=minutes)
    for tick in iter_time_range(start, now, sim.config.interval_seconds):
        for item in sim.tick(tick):
            pub.publish(item)


def run_live(pub: EventPublisher, sim: ColdChainSimulator, duration: float, conn):
    deadline = time.time() + duration if duration > 0 else None
    last_beat = 0.0
    while deadline is None or time.time() < deadline:
        tick = datetime.now(timezone.utc)
        for item in sim.tick(tick):
            pub.publish(item)
        pub.flush()
        if time.time() - last_beat > 5:
            heartbeat(conn, "RUNNING", f"sent={pub.sent}")
            last_beat = time.time()
        time.sleep(sim.config.interval_seconds)


def run_burst(pub: EventPublisher, sim: ColdChainSimulator, count: int):
    """Emit `count` ticks as fast as possible, timestamped 'now' (latency testing)."""
    emitted = 0
    while emitted < count:
        tick = datetime.now(timezone.utc)
        for item in sim.tick(tick):
            pub.publish(item)
        pub.flush()
        emitted += 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Savanna Fresh cold-chain IoT simulator")
    parser.add_argument("--mode", choices=["backfill", "live", "burst"], default="live")
    parser.add_argument("--backfill-minutes", type=float, default=12.0)
    parser.add_argument("--then-live", action="store_true", help="backfill first, then continue live")
    parser.add_argument("--interval", type=float, default=5.0, help="simulated seconds between readings per sensor")
    parser.add_argument("--scenario", choices=["mixed", "normal", "breach"], default="mixed")
    parser.add_argument("--seed", type=int, default=0,
                        help="random seed (0 = pick one per run so restarts produce new events)")
    parser.add_argument("--duration", type=float, default=0.0, help="live seconds (0 = until stopped)")
    parser.add_argument("--count", type=int, default=60, help="ticks for burst mode")
    parser.add_argument("--duplicate-rate", type=float, default=0.02)
    parser.add_argument("--out-of-order-rate", type=float, default=0.04)
    parser.add_argument("--late-rate", type=float, default=0.01)
    parser.add_argument("--invalid-rate", type=float, default=0.01)
    args = parser.parse_args(argv)

    settings = get_settings()
    logger = setup_logging("producer")
    db.init_db()
    conn = db.connect()

    # A deterministic simulator + a fixed seed would regenerate identical
    # event ids on every restart, which the pipeline correctly drops as
    # duplicates - so live runs pick a fresh seed unless one is given.
    seed = args.seed if args.seed else int(time.time() * 1000) % 1_000_000
    logger.info("Simulator seed: %d", seed)

    try:
        ensure_topics()
    except KafkaError as exc:
        logger.error("Cannot reach Kafka or create topics: %s", exc)
        heartbeat(conn, "ERROR", f"broker unreachable: {exc}"[:200])
        conn.close()
        return 1

    sim = ColdChainSimulator(SimulatorConfig(
        scenario=args.scenario, interval_seconds=args.interval, seed=seed,
        duplicate_rate=args.duplicate_rate, out_of_order_rate=args.out_of_order_rate,
        late_rate=args.late_rate, invalid_rate=args.invalid_rate, mode=args.mode,
    ))

    producer = build_kafka_producer(settings.kafka_bootstrap)
    pub = EventPublisher(producer, settings.topic_events)
    heartbeat(conn, "RUNNING", "starting")
    logger.info("Producer starting: mode=%s scenario=%s interval=%ss", args.mode, args.scenario, args.interval)

    try:
        if args.mode == "backfill" or (args.mode == "live" and args.then_live):
            sim.config.mode = "backfill"
            logger.info("Backfilling %.1f minutes of history...", args.backfill_minutes)
            run_backfill(pub, sim, args.backfill_minutes)
            pub.flush()
            logger.info("Backfill complete: %d events sent", pub.sent)
        if args.mode == "burst":
            sim.config.mode = "live"
            run_burst(pub, sim, args.count)
        if args.mode == "live" or args.then_live:
            sim.config.mode = "live"
            run_live(pub, sim, args.duration, conn)
    except KeyboardInterrupt:
        logger.info("Producer interrupted")
    except KafkaError as exc:
        logger.error("Kafka error: %s", exc)
        heartbeat(conn, "ERROR", str(exc)[:200])
        return 1
    finally:
        try:
            pub.flush()
        finally:
            producer.close(timeout=10)
            heartbeat(conn, "STOPPED", f"sent={pub.sent}")
            conn.close()
    logger.info("Producer finished: %d events sent, %d failed; broker-acknowledged end offsets %s",
                pub.sent, pub.failed, pub.offset_summary())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

