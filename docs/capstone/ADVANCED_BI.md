# Advanced BI Element - Scope and Evidence

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Tasks:** T-301 (scope decision), T-305 (evidence pack)
**Decision:** DEC-04 (approved) - the existing real-time capability is the mandatory advanced element; predictive tasks T-302 to T-304 are deferred.
**Date:** 2026-12-21

## 1. Requirement

Week 12 capstone checklist: "≥ 1 advanced element (predictive / GenAI / real-time)". Real-time is explicitly one of the three accepted options.

## 2. What the advanced element is

The Savanna Fresh system is a **real-time event-driven BI capability**:

- Kafka ingestion with keyed partitions and consumer groups.
- Event-time tumbling windows with watermarks and a late-event policy.
- A sustained-breach state machine with recovery hysteresis.
- Near-real-time alerting by SMS and a live nine-page dashboard.
- At-least-once delivery with idempotent, replay-safe writes.

## 3. Why it is "advanced" rather than just a dashboard

1. It processes unbounded streams under event-time semantics (not batch or simple polling).
2. It handles disorder, lateness, duplicates and invalid events explicitly and records them.
3. It has measurable latency and a demonstrated failure/recovery path.
4. It produces decisions (incidents, notifications) rather than only charts.

## 4. Evidence

| Evidence | Source |
|---|---|
| Automated tests (breach, windows, pipeline, schema, notifier, database, dashboard, simulator) | `reports\pytest-results-*.xml` |
| End-to-end latency (fresh run) | `reports\latency_result.json` |
| Consumer kill/restart recovery (fresh run) | `reports\recovery_test_result.json` |
| Dashboard screenshots | `evidence\final\` |
| Architecture | `docs\ARCHITECTURE.md` |
| Honest simulation statement | `README.md`, this document |

The fresh CAT 2 runs are recorded in section 6 (filled from the harness output, not from earlier reports).

## 5. Predictive analytics status

- **Deferred** under DEC-04: T-302, T-303 and T-304.
- Real-time already satisfies the mandatory requirement.
- If predictive work is later approved, it must be independently validated, must not change alert behaviour, and must be documented with a model card.
- No predictive model exists in the delivered system; nothing is claimed.

## 6. Fresh CAT 2 evidence run

Executed 2026-12-21 on the CAT 2 copy with the real Kafka broker running.

| Run | Command | Result |
|---|---|---|
| Latency | `python scripts\latency_test.py` | **n = 180** · e2e p50 **1,448 ms**, p95 **1,487 ms** (avg 1,461, max 1,604) · pipeline p50 1,061 ms, p95 1,147 ms |
| Recovery | `python scripts\recovery_test.py` | **PASSED** · 60 produced, 60 processed · lag 30 → 0 · 0 duplicate events · independent replay 60 |

Evidence: `evidence\cat2\p3\latency_result.json`, `latency_report.md`, `recovery_test_result.json`, `recovery_test_report.md`; reports in `reports\`.

The latency is higher than the 724/734 ms measured in the earlier Assignment 2 run - a different run on the same machine, with a 1-second dashboard observation interval. Both are real measurements of their own runs; neither is edited.

## 7. Limitations

- The data is simulated - no physical sensors.
- Single-node broker - durable against process crashes, not disk failure.
- Latency is quantised by the dashboard poll interval and includes producer batching.
- These numbers describe this machine, not a production deployment.
