"""CLI: stream-processing consumer (Kafka -> windows/breach -> SQLite -> topics).

Delivery semantics: at-least-once. The SQLite transaction (including the
event_id dedupe) is committed *before* the Kafka offset is committed, so a
crash can replay events but can never lose them; replays are deduplicated.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import time

from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from app.alerts.notifier import NotificationService
from app.broker.admin import ensure_topics
from app.database import db
from app.common.config import get_settings
from app.common.logging_setup import setup_logging
from app.processing.pipeline import StreamProcessor

_running = True


def _stop(*_args):
    global _running
    _running = False


class KafkaSink:
    def __init__(self, producer: KafkaProducer):
        self.producer = producer

    def send(self, topic: str, key: str | None, value: dict) -> None:
        self.producer.send(
            topic,
            key=key.encode("utf-8") if isinstance(key, str) else key,
            value=json.dumps(value, ensure_ascii=False).encode("utf-8"),
        )


def build_consumer(settings, group_id: str | None = None) -> KafkaConsumer:
    return KafkaConsumer(
        settings.topic_events,
        bootstrap_servers=settings.kafka_bootstrap,
        group_id=group_id or settings.consumer_group,
        client_id="cold-chain-processor",
        enable_auto_commit=False,
        auto_offset_reset="earliest",
        max_poll_records=50,
        session_timeout_ms=30000,
        heartbeat_interval_ms=5000,
        request_timeout_ms=40000,
        api_version_auto_timeout_ms=15000,
        consumer_timeout_ms=1000,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Cold-chain stream processor")
    parser.add_argument("--group", default=None, help="override consumer group id")
    parser.add_argument("--topic", default=None, help="override source topic")
    parser.add_argument("--max-events", type=int, default=0, help="stop after N records (0 = never)")
    parser.add_argument("--idle-timeout", type=float, default=0.0,
                        help="stop after N seconds without new records (0 = never)")
    parser.add_argument("--from-beginning", action="store_true",
                        help="start from the earliest offset for a fresh group (replay)")
    args = parser.parse_args(argv)

    settings = get_settings()
    if args.topic:
        settings.topic_events = args.topic
    if args.group:
        settings.consumer_group = args.group
    logger = setup_logging("consumer")
    db.init_db()
    conn = db.connect()

    def beat(status: str, detail: str) -> None:
        """Heartbeat write that can never leave a lock or kill the stream."""
        try:
            db.heartbeat(conn, "consumer", status, detail, pid=os.getpid())
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    try:
        ensure_topics()
    except KafkaError as exc:
        logger.error("Cannot reach Kafka to ensure topics: %s", exc)
        beat("ERROR", f"broker unreachable: {exc}"[:200])
        conn.close()
        return 1

    consumer = build_consumer(settings, args.group)
    if args.from_beginning or args.group:
        # fresh group: earliest is already the default; explicit for clarity
        pass
    producer = KafkaProducer(
        bootstrap_servers=settings.kafka_bootstrap,
        acks="all", retries=5, linger_ms=10,
    )
    processor = StreamProcessor(
        conn=conn, settings=settings, sink=KafkaSink(producer),
        notifier=NotificationService(settings), logger=logger,
    )
    beat("RUNNING", "polling")
    logger.info("Consumer started: group=%s topic=%s", args.group or settings.consumer_group, settings.topic_events)

    processed_since_commit = 0
    total = 0
    last_beat = 0.0
    last_activity = time.time()
    try:
        while _running:
            records = consumer.poll(timeout_ms=500)
            if not records:
                if args.idle_timeout and time.time() - last_activity > args.idle_timeout:
                    logger.info("Idle for %.0fs, stopping (--idle-timeout)", args.idle_timeout)
                    break
                if time.time() - last_beat > 5:
                    beat("RUNNING", f"idle; processed={total} " + json.dumps(processor.stats.as_dict()))
                    last_beat = time.time()
                continue

            batch_count = 0
            offsets: dict[tuple[int], int] = {}
            last_activity = time.time()
            for tp, batch in records.items():
                for record in batch:
                    try:
                        processor.process_record(raw_value=record.value, partition=record.partition,
                                                 offset=record.offset)
                    except Exception as exc:  # never let one bad record kill the stream
                        db.record_processing_error(conn, "consumer", f"record failed: {exc}",
                                                   detail=f"partition={record.partition} offset={record.offset}")
                        processor.stats.errors += 1
                        logger.exception("Record failed at partition %s offset %s", record.partition, record.offset)
                    batch_count += 1
                    offsets[tp.partition] = record.offset + 1
                    total += 1

            # 1) durable DB write first
            conn.commit()
            # 2) then the broker offset - at-least-once
            consumer.commit()
            for partition, offset in offsets.items():
                db.log_consumer_offset(conn, args.group or settings.consumer_group,
                                       settings.topic_events, partition, offset, note=f"batch of {batch_count}")
            conn.commit()
            processed_since_commit += batch_count

            if time.time() - last_beat > 5:
                beat("RUNNING", f"processed={total} " + json.dumps(processor.stats.as_dict()))
                last_beat = time.time()
                logger.info("Processed %d records total (batch %d)", total, batch_count)
            if args.max_events and total >= args.max_events:
                logger.info("Reached --max-events=%d, stopping", args.max_events)
                break
    except KafkaError as exc:
        logger.error("Kafka error: %s", exc)
        db.record_processing_error(conn, "consumer", f"kafka error: {exc}")
        beat("ERROR", str(exc)[:200])
    except KeyboardInterrupt:
        pass
    finally:
        try:
            emitted = processor.finalize()
            logger.info("Finalized %d open windows at shutdown", emitted)
            conn.commit()
            consumer.commit()
        except Exception:
            pass
        beat("STOPPED", json.dumps(processor.stats.as_dict()))
        consumer.close()
        producer.close(timeout=10)
        conn.close()
        logger.info("Consumer stopped: %s", processor.stats.as_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


