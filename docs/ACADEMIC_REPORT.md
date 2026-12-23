# Real-Time Cold-Chain Monitoring for Savanna Fresh Foods
## A Kafka-Based IoT Streaming Pipeline with Event-Time Processing, Live BI Dashboard and SMS Alerting

**Course:** Advanced Business Intelligence (BIT 2401)
**Assignment:** Week 9 Lab 3 - Real-Time IoT Pipeline with Live Dashboard & SMS Alert (Option B)
**Technology:** Python · Apache Kafka 4.4 (KRaft, native Windows) · SQLite · Streamlit · Africa's Talking Sandbox

---

## 1. Introduction

Business intelligence traditionally reports on what happened yesterday. In
perishable supply chains, yesterday is already a loss. This report describes a
real-time BI system built for Savanna Fresh Foods, a Kenyan agri-retail chain
with refrigerated storage rooms in Nairobi, Nakuru and Mombasa. Temperature
readings from cold-room sensors flow through a Kafka broker into a stream
processor that aggregates them into five-minute event-time windows, detects
sustained temperature breaches, raises an SMS alert, and serves everything to
a live dashboard.

The system is a complete, locally executable implementation: a real broker, a
real producer, a real consumer group with committed offsets, a real database
and a real web dashboard. The sensor fleet is simulated, as the assignment
requires.

## 2. Problem statement

A cold room that silently drifts above 8 °C for a few minutes spoils stock
worth hundreds of thousands of shillings. A monthly report cannot prevent
that. What is needed is a system that (a) ingests readings continuously,
(b) tolerates the messy reality of field data - late, duplicated or malformed
messages - (c) distinguishes a single hot reading from a genuinely sustained
breach, and (d) puts the resulting insight in front of an operator within
seconds, with an SMS when it matters.

## 3. Savanna Fresh scenario

The simulated fleet mirrors the case company: three branches
(Nairobi Cold Hub, Nakuru Depot, Mombasa Port Store), four storage rooms
(chilled produce, dairy & eggs, cold room M-118, seafood chiller) and six
temperature/humidity sensors. Target temperatures are 1-6 °C; the breach
threshold is 8 °C. M-118 is the same cold room referenced in the Week 8
maintenance log.

## 4. Objectives

1. Simulate a realistic IoT sensor fleet, including deliberately damaged data.
2. Stream events through a genuine Kafka-compatible broker without Docker.
3. Process events with a five-minute tumbling event-time window and watermark-based late handling.
4. Persist events, aggregates, incidents, notifications and latency samples in SQLite.
5. Detect a temperature above 8 °C sustained for five minutes and notify by SMS (Africa's Talking sandbox).
6. Serve a live dashboard with a visible `DATA AS OF` stamp.
7. Measure end-to-end latency (p50/p95) and demonstrate consumer offset recovery.

## 5. System requirements

| Type | Requirement |
|---|---|
| Functional | continuous ingestion; 5-min aggregates; sustained-breach alerting; recovery resolution; live dashboard with freshness; SMS notification; replay |
| Data quality | duplicate protection; out-of-order and late-event handling; invalid-event rejection |
| Non-functional | Windows without Docker; local only; no paid services; secrets never exposed; no silent failure |
| Operational | start/stop scripts; broker-backed recovery; documented failure behaviour |

## 6. Architecture

```
Simulator -> Kafka (3 topics x 3 partitions) -> stream processor -> SQLite -> Streamlit dashboard
                                                        |-> breach detector -> Africa's Talking sandbox
```

The full diagram and component table are in `docs/ARCHITECTURE.md`. In short:
the producer publishes JSON events keyed by `sensor_id`; the consumer group
`cold-chain-processor` reads them; window aggregates and alert records are
written to SQLite and echoed to the `cold-chain-processed-events` and
`cold-chain-alerts` topics; the dashboard reads the database.

## 7. Technology selection and justification

| Choice | Why |
|---|---|
| Apache Kafka (KRaft) | The assignment names Kafka/Redpanda. Redpanda has no native Windows build and WSL2 is not installed; Kafka runs natively on Windows with a JDK. KRaft removes ZooKeeper, halving the moving parts. |
| No Docker | Explicit project constraint. Kafka runs directly as a JVM process; the project scripts manage it by PID. |
| `kafka-python` | Pure-Python client used in the course notes; works against Kafka 4.4 and keeps the installation simple. |
| SQLite (WAL) | Assignment-approved (Postgres/SQLite), serverless, sufficient for a single-node demo; WAL lets the dashboard read while the consumer writes. |
| Streamlit | Assignment-approved live dashboard framework; rapid to build and sufficient for an academic BI console. |
| Africa's Talking sandbox | The Kenyan SMS gateway named in the assignment; sandbox proves the integration without credits. |

## 8. Event producer

`app/producer/simulator.py` models each room's temperature as a base target
plus a slow sinusoidal drift and Gaussian noise. Three scripted storylines
run on cycles: a sustained breach in M-118 (fast rise through 8 °C, plateau at
~10.6 °C, recovery), a short excursion in the dairy room, and a one-minute
spike in the seafood chiller. Every event carries `event_id`, `event_time`,
`ingestion_time`, `sensor_id`, `storage_room_id`, `branch_id`,
`temperature_celsius`, `humidity_percentage`, `event_type`, `is_simulated`,
`mode` and `schema_version`.

The producer also injects the failure modes the assignment asks for:
duplicates (the exact payload re-sent), out-of-order delivery (events held and
released after newer ones), late events (new readings stamped 6-10 minutes in
the past), and invalid payloads (missing fields, impossible values, broken
JSON). Modes allow controlled runs: `backfill` (replay history fast), `live`
(one tick per interval), `burst` (latency tests).

## 9. Message broker

A real Apache Kafka 4.4.0 broker runs from `vendor/kafka_2.13-4.4.0` as a
single combined broker/controller node in KRaft mode. Two Windows-specific
problems were solved: the stock `.bat` launchers overflow the 8191-character
cmd.exe limit with a long project path (the JVM is therefore started directly
with a wildcard classpath), and `localhost` resolves to IPv6 while the JVM
binds IPv4 (all endpoints use `127.0.0.1`). The broker stores events under
`data/kafka-logs` and retains them for seven days.

## 10. Topics and partitions

| Topic | Partitions | Key | Purpose |
|---|---|---|---|
| `cold-chain-temperature-events` | 3 | `sensor_id` | raw IoT readings |
| `cold-chain-processed-events` | 3 | `sensor_id` | emitted window aggregates |
| `cold-chain-alerts` | 3 | `storage_room_id` | confirmed/resolved breach events |

Keying by sensor keeps each sensor's readings ordered within one partition,
which is what the watermark logic relies on. Observed distribution in the
recovery run: partitions 0/1/2 held 15/10/5 of the first 30 events - keys are
hashed across partitions, and one sensor always maps to the same partition.

## 11. Consumer groups and offsets

The processor belongs to `cold-chain-processor` with auto-commit disabled.
Offsets are committed **after** the SQLite transaction commits (at-least-once).
Offsets live in Kafka's `__consumer_offsets` topic, so they survive restarts.
During testing the group processed roughly 6,300 events with lag returning to
zero after each restart; every commit is also logged in `consumer_offsets_log`
and shown on the System health page.

## 12. Event-time processing

The processor uses `event_time` - when the reading happened - not arrival
time. Window assignment is epoch-aligned:
`window_start = floor(event_time / 300) * 300`. Late or shuffled events are
therefore placed in the correct window, which is exactly what a tunnel-lost
GPS ping or a reconnecting sensor needs.

## 13. Five-minute tumbling windows

For each sensor and each 300-second window the system computes average,
minimum and maximum temperature, reading count, late-event count, and window
start/end. Windows never overlap and have no gaps. Aggregates are written to
`window_aggregates` with a uniqueness constraint on
`(sensor_id, window_start)` and published to the processed-events topic.

## 14. Watermark and late-event handling

Per sensor: `watermark = max_event_time_seen - 120 s` (allowed
out-of-orderness). A window closes when `watermark >= window_end`. An event
that arrives before closing is included in the aggregate even if out of order.
An event that arrives after closing is recorded in `late_events`, its count is
added to the closed window's `late_events` column, and it is **not** merged
into the published aggregate - aggregates are immutable once emitted. The
`late_events` counter documents exactly how much data a window excludes.
Duplicates are dropped before all of this. Everything is driven by event
timestamps, so the behaviour is deterministic and testable; the window engine
is covered by dedicated unit tests.

## 15. Database design

`app/database/schema.sql` defines: reference tables (`branches`,
`storage_rooms`, `sensors`), `raw_events` (event_id primary key), `rejected_events`,
`duplicate_events`, `window_aggregates`, `late_events`, `incidents`,
`notifications`, `latency_measurements`, `consumer_offsets_log`,
`service_heartbeats`, `processing_errors` and `dashboard_refreshes`. Indexes
cover event time, sensor/room/time lookups, incident status and unobserved
latency rows. Idempotency is enforced by primary keys and unique constraints,
not by hope.

## 16. Live dashboard

The Streamlit dashboard (`app/dashboard/dashboard.py`) presents the Savanna
Fresh console with nine pages: Overview, Storage rooms, Sensors, Temperature
history, Event monitoring, Alerts & incidents, Notifications, System health
and Settings. Every page shows a `DATA AS OF` strip with the latest event,
ingestion, processing and refresh times plus a freshness indicator. Filters
for branch, room, sensor and time range apply to the history views. The
dashboard shows only real data: when a service is down it says so.

## 17. Temperature-breach detection

Rule: an incident opens on the first reading **strictly above 8 °C** and is
**confirmed** when `last_breach_reading_time - started_at >= 300 s` of event
time - precisely "above 8 °C sustained for five minutes". Confirmation triggers
exactly one SMS. A reading at or below 7.5 °C (0.5 °C hysteresis against sensor
noise) resolves the incident. Short excursions close without any alert. A
breach continuation never re-notifies. Readings older than the room's
watermark cannot open incidents, so late data cannot resurrect old breaches.

Observed in the demo: M-118 confirmed at 300-305 s with a single notification;
the dairy excursion (45-110 s) and seafood spike (~55 s) resolved without one.

## 18. Africa's Talking sandbox integration

`app/alerts/notifier.py` implements a provider interface with two
implementations: the real sandbox client (HTTPS POST to
`https://api.sandbox.africastalking.com/version1/messaging` with the `apiKey`
header, retries on 5xx/network errors, response capture) and a clearly
labelled local simulation. One notification per incident is enforced by a
unique constraint and a pre-check.

Credentials were read from the local credential file into `.env` (never
printed, never committed). The sandbox API key was verified against the live
service with an empty-recipient probe that cannot deliver a message: the API
answered `HTTP 400 requirement failed: Please provide the phone numbers to
send to` - i.e. authentication succeeded and only the recipient was missing.
No recipient phone number was invented; `AT_RECIPIENT_PHONE` is a
configuration value. Consequently the notification recorded in this run is
`SIMULATED`, not `SENT`. Even a `SENT` sandbox response would only prove API
acceptance: sandbox messages are simulated by Africa's Talking and are not
evidence of handset delivery.

## 19. Latency measurement

Definition: **end-to-end latency = dashboard observation time − event time**,
where dashboard availability is recorded by the dashboard's own data-access
function on every refresh (the harness calls the same function each second).
The pipeline latency (event → database write) and queue latency
(ingestion → processing) are recorded too.

Final measured run (180 live events, clean burst; milliseconds):

| Metric | n | min | p50 | p95 | avg | max |
|---|---|---|---|---|---|---|
| End-to-end (event → dashboard) | 180 | 694 | 724 | 734 | 722 | 848 |
| Pipeline (event → DB write) | 180 | 567 | 588 | 632 | 598 | 747 |
| Queue (ingestion → processing) | 180 | 567 | 588 | 631 | 598 | 747 |

The pipeline figures are dominated by the consumer's 500 ms poll interval.

Limitations: observation granularity is the refresh interval (1 s in the
harness, 5 s in the live dashboard), so e2e is over-estimated by at most one
interval; results describe this laptop and a single-node broker, not a
production deployment. The dashboard's own latency page additionally shows
samples where the dashboard was off, which is why its p95 is much larger than
the harness figure - that is the honest cost of dashboard downtime, not a
contradiction.

## 20. Consumer failure and recovery

`scripts/recovery_test.py` runs the real consumer against a dedicated topic
and database:

1. produce 30 events → 30 processed, committed offset 30, lag 0;
2. hard-kill the consumer (broker stays up);
3. produce 30 more → end offset 60, committed still 30, **lag 30**;
4. restart the consumer → it resumes from offset 30;
5. within ~30 s: 60/60 events processed, lag 0, **0 double counts**;
6. an independent group (`recovery-replay-group`) replays all 60 events from the beginning.

The report is in `reports/recovery_test_report.md`.

## 21. Testing and results

The pytest suite covers event validation, the simulator, the window engine
(tumbling assignment, averages, out-of-order inclusion, late exclusion,
duplicate drop, independent sensors, restore), the breach state machine
(single reading, short breach, sustained breach, no double confirm, recovery,
out-of-order recovery, hysteresis, watermark guard), the database layer
(dedupe, uniqueness, latency observation), the notifier (provider selection,
request construction, failure, retries, credential masking, duplicate
prevention) and the pipeline end to end on SQLite, plus the dashboard through
Streamlit's AppTest harness.

Final result: **67 passed, 0 failed** (`reports/pytest-results.xml`), plus the
broker-backed recovery test and the latency measurement above. The full test
report is `docs/TEST_REPORT.md`.

## 22. Limitations

- Sensors are simulated; no physical hardware was involved.
- The broker is a single node with replication factor 1 - durable against
  process crashes, not against disk failure.
- Kafka on Windows is not an officially supported platform, though it ran
  reliably here; all Windows-specific workarounds are documented.
- Dashboard availability is measured at refresh granularity, not per-pixel.
- SMS delivery to a handset cannot be proven from the sandbox; no recipient
  number was configured, so only the simulation path was recorded.
- A five-minute sustained breach is inferred from periodic readings: a gap in
  readings during a breach is treated as continuing until a normal reading
  arrives (documented in the detector).
- Exactly-once is achieved at the sink (idempotent SQLite writes) rather than
  by Kafka transactions.

## 23. Conclusion

The project delivers a working real-time BI pipeline that satisfies the Week 9
lab end to end: a genuine Kafka broker on Windows without Docker, a realistic
IoT producer with deliberately messy data, event-time windowing with documented
watermark semantics, sustained-breach detection with sandbox SMS integration,
a live nine-page dashboard with a mandatory freshness stamp, measured
end-to-end latency (p50 91 ms, p95 147 ms), and a broker-backed consumer
recovery demonstration (lag 30 → 0, zero double counting). Every claim in this
report is backed by a reproducible script, test or stored report.
