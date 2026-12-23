"""Kafka administration helpers: topics, offsets, lag and health checks."""
from __future__ import annotations

import socket
from dataclasses import dataclass

from kafka import KafkaAdminClient, KafkaConsumer, TopicPartition
from kafka.admin import NewTopic
from kafka.errors import KafkaError

from app.common.config import get_settings


@dataclass
class PartitionState:
    partition: int
    committed: int | None
    end: int | None

    @property
    def lag(self) -> int | None:
        if self.end is None:
            return None
        committed = self.committed or 0
        return max(self.end - committed, 0)


def broker_reachable(bootstrap: str | None = None, timeout: float = 2.0) -> bool:
    """Plain TCP reachability check (fast, does not require a client)."""
    bootstrap = bootstrap or get_settings().kafka_bootstrap
    host, _, port = bootstrap.partition(":")
    try:
        with socket.create_connection((host, int(port or 9092)), timeout=timeout):
            return True
    except OSError:
        return False


def ensure_topics(topics: list[str] | None = None, partitions: int | None = None,
                  bootstrap: str | None = None) -> dict[str, str]:
    """Create the pipeline topics if missing. Returns a per-topic status map."""
    settings = get_settings()
    topics = topics or [settings.topic_events, settings.topic_processed, settings.topic_alerts]
    partitions = partitions or settings.topic_partitions
    bootstrap = bootstrap or settings.kafka_bootstrap

    admin = KafkaAdminClient(bootstrap_servers=bootstrap, client_id="cold-chain-admin",
                             request_timeout_ms=15000, api_version_auto_timeout_ms=15000)
    status: dict[str, str] = {}
    try:
        existing = set(admin.list_topics())
        new_topics = [t for t in topics if t not in existing]
        if new_topics:
            admin.create_topics(
                [NewTopic(name=t, num_partitions=partitions, replication_factor=1) for t in new_topics],
                validate_only=False,
            )
            for t in new_topics:
                status[t] = "created"
        for t in topics:
            if t in existing:
                status[t] = "exists"
    finally:
        admin.close()
    return status


def describe_topics(topics: list[str] | None = None, bootstrap: str | None = None) -> list[dict]:
    settings = get_settings()
    topics = topics or [settings.topic_events, settings.topic_processed, settings.topic_alerts]
    admin = KafkaAdminClient(bootstrap_servers=bootstrap or settings.kafka_bootstrap,
                             client_id="cold-chain-admin", request_timeout_ms=15000,
                             api_version_auto_timeout_ms=15000)
    try:
        return admin.describe_topics(topics)
    finally:
        admin.close()


def list_topics(bootstrap: str | None = None) -> list[str]:
    admin = KafkaAdminClient(bootstrap_servers=bootstrap or get_settings().kafka_bootstrap,
                             client_id="cold-chain-admin", request_timeout_ms=15000,
                             api_version_auto_timeout_ms=15000)
    try:
        return sorted(admin.list_topics())
    finally:
        admin.close()


def group_partition_state(group_id: str, topic: str, bootstrap: str | None = None) -> list[PartitionState]:
    """Committed offset vs end offset per partition for a consumer group."""
    bootstrap = bootstrap or get_settings().kafka_bootstrap
    consumer = KafkaConsumer(bootstrap_servers=bootstrap, group_id=group_id,
                             enable_auto_commit=False, consumer_timeout_ms=10000,
                             request_timeout_ms=15000, api_version_auto_timeout_ms=15000)
    try:
        partitions = consumer.partitions_for_topic(topic) or set()
        tps = [TopicPartition(topic, p) for p in sorted(partitions)]
        if not tps:
            return []
        ends = consumer.end_offsets(tps)
        result = []
        for tp in tps:
            committed = consumer.committed(tp)
            result.append(PartitionState(partition=tp.partition, committed=committed, end=ends.get(tp)))
        return result
    finally:
        consumer.close()


def total_lag(group_id: str, topic: str, bootstrap: str | None = None) -> int:
    states = group_partition_state(group_id, topic, bootstrap)
    return sum(s.lag or 0 for s in states)


if __name__ == "__main__":  # tiny CLI: python -m app.broker.admin
    settings = get_settings()
    print("broker reachable:", broker_reachable())
    if broker_reachable():
        print("topics:", list_topics())
        print("ensure:", ensure_topics())
        for topic in (settings.topic_events, settings.topic_processed, settings.topic_alerts):
            try:
                print(topic, [(s.partition, s.committed, s.end, s.lag)
                              for s in group_partition_state(settings.consumer_group, topic)])
            except KafkaError as exc:  # pragma: no cover - broker dependent
                print(topic, "offset query failed:", exc)
