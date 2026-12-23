"""End-to-end latency measurement (event time -> dashboard availability).

Definition used (documented in docs/LATENCY_REPORT.md):

  e2e latency        = dashboard_observed_at - event_time
  pipeline latency   = db_write_time         - event_time   (processing + DB write)
  queue latency      = processing_time      - ingestion_time (broker + poll)

The harness is self-contained and repeatable: it creates a unique topic,
starts its OWN stream-consumer process against a dedicated database (the same
real consumer code), produces a clean burst of live events, waits for them to
be processed, then plays the dashboard: it calls the dashboard's own
`observe_visible_events` every second until every event is observed.

Requires the Kafka broker to be running.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kafka import KafkaAdminClient, KafkaProducer  # noqa: E402
from kafka.admin import NewTopic  # noqa: E402

from app.broker import admin  # noqa: E402
from app.common.config import get_settings  # noqa: E402
from app.common.stats import summary  # noqa: E402
from app.common.timeutil import fmt_ts, now_iso, now_utc  # noqa: E402
from app.dashboard import data_access as da  # noqa: E402
from app.database import db  # noqa: E402
from app.producer.simulator import ColdChainSimulator, SimulatorConfig  # noqa: E402

PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
RUN_ID = datetime.now().strftime("%Y%m%d%H%M%S")
TOPIC = f"cold-chain-latency-test-{RUN_ID}"
GROUP = f"latency-demo-group-{RUN_ID}"
DB_PATH = ROOT / "data" / "latency_test.db"
REPORT_MD = ROOT / "reports" / "latency_report.md"
REPORT_JSON = ROOT / "reports" / "latency_result.json"
TICKS = 30
OBSERVE_INTERVAL = 1.0


def log(msg: str) -> None:
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def wait_for(predicate, timeout: float, what: str, interval: float = 0.5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        value = predicate()
        if value:
            return value
        time.sleep(interval)
    raise TimeoutError(f"timed out waiting for {what}")


def create_topic() -> None:
    client = KafkaAdminClient(bootstrap_servers=get_settings().kafka_bootstrap,
                              api_version_auto_timeout_ms=15000)
    try:
        if TOPIC not in set(client.list_topics()):
            client.create_topics([NewTopic(name=TOPIC, num_partitions=3, replication_factor=1)])
    finally:
        client.close()


def start_consumer() -> subprocess.Popen:
    env = os.environ.copy()
    env["DB_PATH"] = str(DB_PATH)
    out = open(ROOT / "logs" / "consumer-latency.out.log", "ab")
    err = open(ROOT / "logs" / "consumer-latency.err.log", "ab")
    return subprocess.Popen(
        [PY, "-m", "app.consumer.run_consumer", "--group", GROUP, "--topic", TOPIC],
        cwd=str(ROOT), env=env, stdout=out, stderr=err,
    )


def kill_tree(pid: int) -> None:
    subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)


def produce_burst() -> int:
    """Clean burst (no duplicates/disorder) of live events with current timestamps."""
    producer = KafkaProducer(
        bootstrap_servers=get_settings().kafka_bootstrap, acks="all", retries=5,
        key_serializer=lambda k: k.encode(),
        value_serializer=lambda v: json.dumps(v).encode(),
    )
    sim = ColdChainSimulator(
        SimulatorConfig(seed=123, duplicate_rate=0, out_of_order_rate=0, late_rate=0,
                        invalid_rate=0, mode="live"),
        now=datetime.now(timezone.utc),
    )
    sent = 0
    for _ in range(TICKS):
        for event in sim.tick(datetime.now(timezone.utc)):
            sensor_id = event["sensor_id"] if isinstance(event, dict) else None
            producer.send(TOPIC, key=sensor_id, value=event)
            sent += 1
    producer.flush(timeout=30)
    producer.close(timeout=10)
    return sent


def db_count(sql: str, params=()) -> int:
    if not DB_PATH.exists():
        return 0
    with db.session(DB_PATH) as conn:
        return conn.execute(sql, params).fetchone()[0]


def main() -> int:
    if not admin.broker_reachable():
        log("broker not reachable - start the system first")
        return 1
    for suffix in ("", "-wal", "-shm"):
        p = Path(str(DB_PATH) + suffix)
        if p.exists():
            p.unlink()
    db.init_db(DB_PATH)
    create_topic()

    consumer = start_consumer()
    log(f"consumer started (pid {consumer.pid}, group {GROUP})")
    wait_for(lambda: db_count("SELECT COUNT(*) FROM sensors") >= 1, 60, "consumer database ready")

    run_start = fmt_ts(now_utc())
    log(f"measurement run starts at {run_start}")
    sent = produce_burst()
    log(f"produced {sent} clean live events")

    wait_for(lambda: db_count(
        "SELECT COUNT(*) FROM latency_measurements WHERE mode='live' AND event_time >= ?",
        (run_start,)) >= sent, 180, "consumer to process the burst")
    log("all events processed; observing like the dashboard...")

    observations = 0
    deadline = time.time() + 120
    while time.time() < deadline:
        with db.session(DB_PATH) as conn:
            observations += db.observe_visible_events(conn)
            pending = conn.execute(
                "SELECT COUNT(*) FROM latency_measurements "
                "WHERE mode='live' AND event_time >= ? AND dashboard_observed_at IS NULL",
                (run_start,)).fetchone()[0]
        if pending == 0:
            break
        time.sleep(OBSERVE_INTERVAL)
    log(f"dashboard observation complete ({observations} events observed)")

    with db.session(DB_PATH) as conn:
        rows = conn.execute(
            "SELECT e2e_latency_ms, pipeline_latency_ms, "
            "(julianday(processing_time)-julianday(ingestion_time))*86400000.0 AS queue_ms "
            "FROM latency_measurements WHERE mode='live' AND event_time >= ? "
            "AND e2e_latency_ms IS NOT NULL", (run_start,)).fetchall()
    e2e = [r["e2e_latency_ms"] for r in rows]
    pipeline = [r["pipeline_latency_ms"] for r in rows if r["pipeline_latency_ms"] is not None]
    queue = [r["queue_ms"] for r in rows]

    kill_tree(consumer.pid)
    consumer.wait(timeout=30)

    result = {
        "started_at": run_start,
        "finished_at": now_iso(),
        "definition": "e2e = dashboard_observed_at - event_time; pipeline = db_write_time - event_time",
        "e2e_ms": summary(e2e),
        "pipeline_ms": summary(pipeline),
        "queue_ms": summary(queue),
        "observation_interval_seconds": OBSERVE_INTERVAL,
        "topic": TOPIC,
        "consumer_group": GROUP,
        "database": "data/latency_test.db",
    }
    REPORT_JSON.parent.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(result, indent=2), encoding="utf-8")
    write_markdown(result)
    log(f"e2e p50={result['e2e_ms']['p50']:.0f} ms p95={result['e2e_ms']['p95']:.0f} ms "
        f"n={result['e2e_ms']['count']} -> {REPORT_MD}")
    return 0


def write_markdown(result: dict) -> None:
    e = result["e2e_ms"]
    p = result["pipeline_ms"]
    q = result["queue_ms"]

    def row(label, s):
        def f(v):
            return "-" if v is None else f"{v:,.0f}"
        return f"| {label} | {s['count']} | {f(s['min'])} | {f(s['p50'])} | {f(s['p95'])} | {f(s['avg'])} | {f(s['max'])} |"

    lines = [
        "# End-to-End Latency Report",
        "",
        f"- Run started: {result['started_at']}",
        f"- Run finished: {result['finished_at']}",
        f"- Definition: {result['definition']}",
        f"- Dashboard observation interval: {result['observation_interval_seconds']} s",
        f"- Topic: {result['topic']} · group: {result['consumer_group']} · database: {result['database']}",
        "",
        "## Results (milliseconds)",
        "",
        "| Metric | n | min | p50 | p95 | avg | max |",
        "|---|---|---|---|---|---|---|",
        row("End-to-end (event -> dashboard)", e),
        row("Pipeline (event -> DB write)", p),
        row("Queue (ingestion -> processing)", q),
        "",
        "## Methodology",
        "",
        "1. A unique topic and a dedicated stream-consumer process (the real consumer code)",
        "   are started against a dedicated database.",
        "2. A clean burst of live events with current timestamps is produced.",
        "3. The consumer records event_time, ingestion_time, processing_time and db_write_time",
        "   for every event.",
        "4. Dashboard availability is recorded by the dashboard data-access layer",
        "   (`observe_visible_events`), called every second by this harness - the exact",
        "   function the Streamlit dashboard calls on each refresh.",
        "5. Percentiles use linear interpolation on the sorted samples.",
        "",
        "## Limitations",
        "",
        "- Dashboard availability is quantised by the poll interval (1 s here, 5 s in the",
        "  live dashboard), so e2e latency is over-estimated by at most one interval.",
        "- Samples come from a local single-node broker and a local SQLite database; they",
        "  describe this machine, not a production deployment.",
        "- Latency includes producer batching (linger) and the consumer poll interval.",
        "",
    ]
    REPORT_MD.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
