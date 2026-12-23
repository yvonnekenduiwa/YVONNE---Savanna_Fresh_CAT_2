"""Small operations CLI for the project.

python -m app.manage init-db        create/upgrade the SQLite schema and seed the fleet
python -m app.manage ensure-topics  create the Kafka topics if missing
python -m app.manage status        broker + consumer-group status
python -m app.manage reset-offsets reset the consumer group to the earliest offset (replay)
"""
from __future__ import annotations

import argparse
import sys

from app.common.config import get_settings
from app.database import db


def cmd_init_db(_args) -> int:
    path = db.init_db()
    print(f"database ready: {path}")
    return 0


def cmd_ensure_topics(_args) -> int:
    from app.broker.admin import ensure_topics
    status = ensure_topics()
    for topic, state in status.items():
        print(f"{topic}: {state}")
    return 0


def cmd_status(_args) -> int:
    from app.broker import admin
    settings = get_settings()
    print(f"broker at {settings.kafka_bootstrap}: {'reachable' if admin.broker_reachable() else 'NOT reachable'}")
    if not admin.broker_reachable():
        return 1
    try:
        print("topics:", admin.list_topics())
        for tp in admin.group_partition_state(settings.consumer_group, settings.topic_events):
            print(f"  partition {tp.partition}: committed={tp.committed} end={tp.end} lag={tp.lag}")
    except Exception as exc:
        print("status query failed:", exc)
        return 1
    return 0


def cmd_reset_offsets(_args) -> int:
    from kafka import KafkaConsumer, TopicPartition
    settings = get_settings()
    consumer = KafkaConsumer(bootstrap_servers=settings.kafka_bootstrap, group_id=settings.consumer_group,
                             enable_auto_commit=False, consumer_timeout_ms=10000,
                             api_version_auto_timeout_ms=15000)
    try:
        partitions = consumer.partitions_for_topic(settings.topic_events) or set()
        tps = [TopicPartition(settings.topic_events, p) for p in sorted(partitions)]
        begins = consumer.beginning_offsets(tps)
        consumer.commit({tp: begins[tp] for tp in tps})
        print("consumer group reset to earliest offsets:", {tp.partition: begins[tp] for tp in tps})
    finally:
        consumer.close()
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="app.manage")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init-db").set_defaults(func=cmd_init_db)
    sub.add_parser("ensure-topics").set_defaults(func=cmd_ensure_topics)
    sub.add_parser("status").set_defaults(func=cmd_status)
    sub.add_parser("reset-offsets").set_defaults(func=cmd_reset_offsets)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
