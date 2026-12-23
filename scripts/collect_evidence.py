"""Collect machine-generated evidence summaries into evidence/ as text files."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
EVIDENCE = ROOT / "evidence"

recovery = json.loads((REPORTS / "recovery_test_result.json").read_text(encoding="utf-8"))
s = recovery["summary"]
lines = [
    "Consumer failure and offset recovery - measured evidence",
    "=" * 60,
    f"Topic: {s['topic']}   Consumer group: {s['consumer_group']}",
    "",
    f"{'Events produced':38s}: {s['events_produced']}",
    f"{'Events processed':38s}: {s['events_processed']}",
    f"{'Duplicate events (deduplicated)':38s}: {s['duplicate_events']}",
    f"{'Committed offset before failure':38s}: {s['committed_before_failure']}",
    f"{'Committed offset after recovery':38s}: {s['committed_after_recovery']}",
    f"{'Events produced during downtime':38s}: {s['events_produced_during_downtime']}",
    f"{'Lag before restart':38s}: {s['lag_before_restart']}",
    f"{'Lag after restart':38s}: {s['lag_after_restart']}",
    f"{'Independent replay group events':38s}: {s['replay_events']}",
    f"{'PASSED':38s}: {s['passed']}",
    "",
    "Per-partition offsets (from the report JSON):",
]
for step in recovery["steps"]:
    if step["step"] in ("batch_a_processed", "batch_b_produced_while_down", "recovered"):
        lines.append(f"  [{step['step']}] offsets={json.dumps(step.get('offsets'))}")
(EVIDENCE / "12_recovery_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

latency = json.loads((REPORTS / "latency_result.json").read_text(encoding="utf-8"))
def table(name, s):
    return (f"| {name} | {s['count']} | {s['min']:.0f} | {s['p50']:.0f} | {s['p95']:.0f} | "
            f"{s['avg']:.0f} | {s['max']:.0f} |")
lines = [
    "End-to-end latency - measured evidence",
    "=" * 60,
    f"Run: {latency['started_at']} -> {latency['finished_at']}",
    f"Definition: {latency['definition']}",
    "",
    "| Metric | n | min | p50 | p95 | avg | max |",
    "|---|---|---|---|---|---|---|",
    table("End-to-end (event -> dashboard)", latency["e2e_ms"]),
    table("Pipeline (event -> DB write)", latency["pipeline_ms"]),
    table("Queue (ingestion -> processing)", latency["queue_ms"]),
]
(EVIDENCE / "13_latency_summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("written:", EVIDENCE / "12_recovery_summary.txt", EVIDENCE / "13_latency_summary.txt")
