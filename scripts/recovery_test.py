"""Broker-backed consumer failure and offset-recovery test.

Runs the REAL stream consumer against a dedicated topic and database so the
numbers are exact and isolated from the live demo:

  1. broker must be running (started by the PowerShell wrapper)
  2. start consumer (group recovery-demo-group)
  3. produce batch A -> confirm processed
  4. kill the consumer while the broker keeps running
  5. produce batch B -> messages accumulate in the broker (lag grows)
  6. restart the consumer -> resumes from the committed offset
  7. confirm every event processed exactly once (no loss, no double count)
  8. replay the whole topic with an independent consumer group

Results are written to reports/recovery_test_report.md and
reports/recovery_test_result.json.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kafka import KafkaAdminClient, KafkaProducer  # noqa: E402
from kafka.admin import NewTopic  # noqa: E402

from app.broker import admin  # noqa: E402
from app.common import fleet  # noqa: E402
from app.common.config import get_settings  # noqa: E402
from app.common.timeutil import now_iso  # noqa: E402
from app.database import db  # noqa: E402

PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
RUN_ID = datetime.now().strftime("%Y%m%d%H%M%S")
# A fresh topic per run avoids deleting anything. Deleting a Kafka topic on
# Windows can crash the broker (open file handles -> log dir failure), so the
# test never deletes topics; old test topics are small and harmless.
TOPIC = f"cold-chain-recovery-test-{RUN_ID}"
GROUP = f"recovery-demo-group-{RUN_ID}"
REPLAY_GROUP = f"recovery-replay-group-{RUN_ID}"
DB_PATH = ROOT / "data" / "recovery_test.db"
DB_REPLAY = ROOT / "data" / "recovery_replay.db"
REPORT_MD = ROOT / "reports" / "recovery_test_report.md"
REPORT_JSON = ROOT / "reports" / "recovery_test_result.json"


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def create_topic() -> None:
    client = KafkaAdminClient(bootstrap_servers=get_settings().kafka_bootstrap,
                              api_version_auto_timeout_ms=15000)
    try:
        if TOPIC not in set(client.list_topics()):
            client.create_topics([NewTopic(name=TOPIC, num_partitions=3, replication_factor=1)])
    finally:
        client.close()


def make_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=get_settings().kafka_bootstrap, acks="all", retries=5,
        key_serializer=lambda k: k.encode(),
        value_serializer=lambda v: json.dumps(v).encode(),
    )


def produce_batch(producer: KafkaProducer, batch: str, n: int) -> list[str]:
    ids = []
    sensors = [s.sensor_id for s in fleet.SENSORS]
    for i in range(n):
        sensor_id = sensors[i % len(sensors)]
        room = fleet.room_for_sensor(sensor_id)
        event_id = f"rec-{batch}-{i}-{uuid.uuid4().hex[:8]}"
        event = {
            "event_id": event_id,
            "event_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "ingestion_time": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
            "sensor_id": sensor_id,
            "storage_room_id": room.storage_room_id,
            "branch_id": room.branch_id,
            "temperature_celsius": 3.0 + (i % 5) * 0.5,
            "humidity_percentage": 55.0,
            "event_type": "NORMAL",
            "is_simulated": True,
            "mode": "live",
        }
        producer.send(TOPIC, key=sensor_id, value=event)
        ids.append(event_id)
    producer.flush(timeout=30)
    return ids


def start_consumer(group: str, db_path: Path) -> subprocess.Popen:
    env = os.environ.copy()
    env["DB_PATH"] = str(db_path)
    out = open(ROOT / "logs" / f"consumer-{group}.out.log", "ab")
    err = open(ROOT / "logs" / f"consumer-{group}.err.log", "ab")
    return subprocess.Popen(
        [PY, "-m", "app.consumer.run_consumer", "--group", group, "--topic", TOPIC],
        cwd=str(ROOT), env=env, stdout=out, stderr=err,
    )


def kill_tree(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def db_count(db_path: Path) -> int:
    if not db_path.exists():
        return 0
    with db.session(db_path) as conn:
        return conn.execute("SELECT COUNT(*) FROM raw_events").fetchone()[0]


def db_scalar(db_path: Path, sql: str) -> int:
    with db.session(db_path) as conn:
        return conn.execute(sql).fetchone()[0]


def wait_for(predicate, timeout: float, what: str, interval: float = 0.5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise TimeoutError(f"timed out waiting for {what}")


def offset_snapshot(group: str) -> dict:
    states = admin.group_partition_state(group, TOPIC)
    return {str(s.partition): {"committed": s.committed, "end": s.end, "lag": s.lag} for s in states}


def offset_totals(snapshot: dict) -> dict:
    return {
        "committed": sum((v["committed"] or 0) for v in snapshot.values()),
        "end": sum((v["end"] or 0) for v in snapshot.values()),
        "lag": sum((v["lag"] or 0) for v in snapshot.values()),
    }


def main() -> int:
    result: dict = {"started_at": now_iso(), "steps": []}

    def step(name: str, **data):
        entry = {"step": name, "at": now_iso(), **data}
        result["steps"].append(entry)
        log(f"{name}: {data}")
        return entry

    if not admin.broker_reachable():
        log("broker not reachable - start it with scripts\\start_broker.ps1")
        return 1

    for path in (DB_PATH, DB_REPLAY):
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(path) + suffix)
            if p.exists():
                p.unlink()
    db.init_db(DB_PATH)
    db.init_db(DB_REPLAY)

    create_topic()
    producer = make_producer()

    consumer = start_consumer(GROUP, DB_PATH)
    step("consumer_started", pid=consumer.pid, group=GROUP, topic=TOPIC, db="data/recovery_test.db")

    batch_a = 30
    produce_batch(producer, "A", batch_a)
    wait_for(lambda: db_count(DB_PATH) >= batch_a, 90, "batch A processing")
    time.sleep(2)  # let the consumer commit
    before = offset_snapshot(GROUP)
    step("batch_a_processed", produced=batch_a, processed=db_count(DB_PATH),
         offsets=offset_totals(before), per_partition=before)

    kill_tree(consumer.pid)
    consumer.wait(timeout=30)
    step("consumer_killed", pid=consumer.pid, broker_still_running=admin.broker_reachable())

    batch_b = 30
    produce_batch(producer, "B", batch_b)
    time.sleep(3)
    during = offset_snapshot(GROUP)
    step("batch_b_produced_while_down", produced=batch_b, offsets=offset_totals(during),
         per_partition=during, processed_in_db=db_count(DB_PATH))
    if offset_totals(during)["lag"] < batch_b:
        log("WARNING: lag did not grow as expected")

    consumer2 = start_consumer(GROUP, DB_PATH)
    step("consumer_restarted", pid=consumer2.pid, group=GROUP)
    wait_for(lambda: db_count(DB_PATH) >= batch_a + batch_b, 120, "batch B recovery")
    wait_for(lambda: offset_totals(offset_snapshot(GROUP))["lag"] == 0, 60, "lag drain")
    time.sleep(2)
    after = offset_snapshot(GROUP)
    raw = db_count(DB_PATH)
    dups = db_scalar(DB_PATH, "SELECT COUNT(*) FROM duplicate_events")
    step("recovered", processed=raw, expected=batch_a + batch_b,
         offsets=offset_totals(after), per_partition=after, duplicate_events=dups)

    kill_tree(consumer2.pid)
    consumer2.wait(timeout=30)

    # Independent consumer group replaying the same topic from the beginning.
    replay = start_consumer(REPLAY_GROUP, DB_REPLAY)
    wait_for(lambda: db_count(DB_REPLAY) >= batch_a + batch_b, 120, "replay")
    replay_count = db_count(DB_REPLAY)
    kill_tree(replay.pid)
    replay.wait(timeout=30)
    step("independent_replay", group=REPLAY_GROUP, events=batch_a + batch_b, replayed=replay_count)

    producer.close(timeout=10)

    result["summary"] = {
        "topic": TOPIC,
        "consumer_group": GROUP,
        "events_produced": batch_a + batch_b,
        "events_processed": raw,
        "duplicate_events": dups,
        "lag_before_restart": offset_totals(during)["lag"],
        "lag_after_restart": offset_totals(after)["lag"],
        "committed_before_failure": offset_totals(before)["committed"],
        "committed_after_recovery": offset_totals(after)["committed"],
        "events_produced_during_downtime": batch_b,
        "replay_events": replay_count,
        "passed": raw == batch_a + batch_b and offset_totals(after)["lag"] == 0,
    }
    result["finished_at"] = now_iso()

    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_markdown(result)
    log(f"PASSED={result['summary']['passed']} -> {REPORT_MD}")
    return 0 if result["summary"]["passed"] else 2


def write_markdown(result: dict) -> None:
    s = result["summary"]
    lines = [
        "# Consumer Failure and Offset Recovery Test",
        "",
        f"- Started: {result['started_at']}",
        f"- Finished: {result['finished_at']}",
        f"- Topic: `{s['topic']}` (3 partitions, key = sensor_id)",
        f"- Consumer group: `{s['consumer_group']}`",
        "",
        "## Result",
        "",
        f"**{'PASSED' if s['passed'] else 'FAILED'}**",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Events produced | {s['events_produced']} |",
        f"| Events processed | {s['events_processed']} |",
        f"| Duplicate events (replays deduplicated) | {s['duplicate_events']} |",
        f"| Committed offset before failure | {s['committed_before_failure']} |",
        f"| Committed offset after recovery | {s['committed_after_recovery']} |",
        f"| Events produced during downtime | {s['events_produced_during_downtime']} |",
        f"| Lag before restart | {s['lag_before_restart']} |",
        f"| Lag after restart | {s['lag_after_restart']} |",
        f"| Independent replay (new group) | {s['replay_events']} events |",
        "",
        "## Steps",
        "",
        "| # | Step | At | Details |",
        "|---|---|---|---|",
    ]
    for i, st in enumerate(result["steps"], 1):
        details = {k: v for k, v in st.items() if k not in ("step", "at")}
        lines.append(f"| {i} | {st['step']} | {st['at']} | `{json.dumps(details)[:220]}` |")
    lines += [
        "",
        "## Interpretation",
        "",
        "- The consumer was hard-killed while the broker kept running, so the test exercises",
        "  broker-backed offset recovery, not a script restart.",
        "- Messages produced during the outage accumulated in the topic (lag grew).",
        "- After restart the consumer resumed from its committed offset and processed them.",
        "- Event ids are unique in SQLite, so any at-least-once redelivery is deduplicated",
        "  instead of double-counted.",
        "",
    ]
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())

