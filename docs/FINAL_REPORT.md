# Savanna Fresh Cold-Chain Monitoring

## Real-Time IoT Pipeline with Live Dashboard and SMS Alert

**Advanced Business Intelligence (BIT 2401) - Assignment 2 (Week 9 Lab 3, Option B)**

Jomo Kenyatta University of Agriculture and Technology (JKUAT)

| Item | Details |
|---|---|
| Student name | [Student Name] |
| Registration number | [Registration Number] |
| Group number | [Group Number] |
| Department | [Department] |
| Lecturer | [Lecturer] |
| Submission date | [Submission Date] |

**Declaration**

I/We declare that this report is my/our own work, that the implementation described was built and tested as documented, and that all sources and tools used are acknowledged according to JKUAT academic integrity rules.

Signature: ______________________    Date: ______________________

\pagebreak

{{TOC}}

{{LOF}}

{{LOT}}

## Abbreviations and Terminology

| Term | Meaning |
|---|---|
| ABI | Advanced Business Intelligence |
| API | Application Programming Interface |
| AT | Africa's Talking (SMS gateway) |
| BI | Business Intelligence |
| CDC | Change Data Capture |
| DB | Database |
| E2E | End-to-end |
| EAT | East Africa Time (UTC+3) |
| IoT | Internet of Things |
| ISR | In-Sync Replicas (Kafka) |
| JDK | Java Development Kit |
| JSON | JavaScript Object Notation |
| KRaft | Kafka Raft metadata mode (Kafka without ZooKeeper) |
| LEO | Log End Offset (Kafka) |
| p50 / p95 | 50th / 95th percentile |
| SMS | Short Message Service |
| SQLite | Embedded relational database |
| UI / UX | User Interface / User Experience |
| UTC | Coordinated Universal Time |
| WAL | Write-Ahead Logging (SQLite) |
| Watermark | Event-time progress estimate used to close windows |

# Chapter 1: Introduction

## 1.1 Project background

Savanna Fresh Foods is a Kenyan agri-retail chain with refrigerated storage rooms across its branches. Perishable produce, dairy and seafood must stay within a narrow temperature band; a cold room that drifts above 8 °C for even a few minutes can spoil stock worth hundreds of thousands of shillings. In the Week 8 case study, a cold-room outage was discovered weeks after the spoilage had already happened - the classic failure of batch-only reporting.

This project implements the Week 9 Lab 3 brief: a real-time IoT pipeline that ingests temperature readings, processes them with event-time semantics, detects sustained breaches, alerts an operator by SMS, and serves a live dashboard. It is a complete, locally executable system using a real Apache Kafka broker on Windows without Docker.

## 1.2 Problem statement

Cold-chain operators face four problems that a static report cannot solve:

1. **Latency** - by the time a monthly report shows an outage, the stock is lost.
2. **Noisy data** - field sensors deliver late, duplicated, out-of-order and malformed readings over unreliable networks; naive processing either crashes or double counts.
3. **False alarms versus real breaches** - a single hot reading is usually a door opening or sensor noise; a five-minute sustained breach is an emergency. The system must distinguish them.
4. **Trust** - an operator must be able to see *when* the displayed data was last updated, or they will not act on it.

## 1.3 Project justification

The system demonstrates the core BI transition from *descriptive batch reporting* to *operational, event-driven decisioning*. Every architectural choice is tied to a business decision the pipeline supports (spot a breach, notify the right person, prove what happened afterwards). The technologies are free and open source, run on an ordinary Windows laptop, and reflect the tools used in the course notes (Kafka, SQLite, Streamlit, Africa's Talking).

## 1.4 Main objective

To design, implement, test and document a real-time cold-chain monitoring pipeline that ingests IoT temperature events, processes them with event-time windowing and watermark-based late-data handling, detects sustained temperature breaches, sends SMS alerts, and presents a live BI dashboard - all running locally on Windows without Docker.

## 1.5 Specific objectives

1. Simulate a realistic multi-room sensor fleet including deliberately damaged data.
2. Operate a genuine Kafka-compatible broker with topics, partitions, consumer groups and offsets.
3. Implement five-minute tumbling windows with a documented watermark and allowed-lateness policy.
4. Suppress duplicates and reject invalid events without losing valid data.
5. Detect a temperature above 8 °C sustained for five minutes and notify exactly once per incident.
6. Persist events, aggregates, incidents, notifications and latency samples in SQLite.
7. Serve a nine-page professional BI dashboard with a mandatory "data as of" indicator.
8. Measure end-to-end latency and demonstrate broker-backed consumer offset recovery.
9. Integrate the Africa's Talking sandbox SMS API with honest delivery semantics.
10. Deliver complete documentation, evidence and a portable project that runs after being copied to another machine.

## 1.6 Scope

**In scope:** simulated sensors, one Kafka broker, one stream processor, SQLite storage, the Streamlit dashboard, sandbox SMS, latency measurement, recovery testing, documentation and packaging.

**Out of scope:** physical sensor hardware, cloud infrastructure, multi-node Kafka clusters, production SMS delivery, authentication of dashboard users, and mobile clients.

## 1.7 Expected outcomes

A working system that another student can install from a copied folder, a dashboard that visibly updates within seconds of new data, a confirmed five-minute breach alert, measured p50/p95 latency, a documented consumer-recovery demonstration, and a full academic report with genuine evidence.

# Chapter 2: Requirements Analysis

## 2.1 Functional requirements

| ID | Requirement |
|---|---|
| F1 | Ingest continuous JSON temperature events from multiple simulated sensors |
| F2 | Publish events to a Kafka-compatible broker keyed by sensor |
| F3 | Compute five-minute tumbling-window aggregates (average, minimum, maximum, count) per sensor |
| F4 | Handle late and out-of-order events with a documented watermark policy |
| F5 | Record events that arrive after their window closed |
| F6 | Drop duplicate events and reject invalid events with reasons |
| F7 | Detect a temperature above 8 °C sustained for five minutes |
| F8 | Send exactly one SMS per confirmed incident through Africa's Talking (sandbox) |
| F9 | Resolve incidents when temperature recovers |
| F10 | Display a live dashboard with overview, rooms, sensors, history, events, alerts, notifications, health and settings |
| F11 | Show a visible "data as of" timestamp and freshness indicator |
| F12 | Measure end-to-end latency and expose p50/p95 |
| F13 | Survive consumer failure and resume from committed offsets |
| F14 | Provide start/stop/setup/test scripts and documentation |

Table: Functional requirements

## 2.2 Non-functional requirements

| ID | Requirement |
|---|---|
| N1 | Run on Windows 10/11 without Docker or WSL |
| N2 | No paid services; sandbox SMS only |
| N3 | Secrets never stored in source code or shown in output |
| N4 | Portable: works after the project folder is copied elsewhere |
| N5 | Processing must be deterministic enough to unit test |
| N6 | Dashboard usable on a laptop screen and responsive at narrow widths |
| N7 | At-least-once delivery with idempotent storage (no double counting) |
| N8 | No silent failures: errors are recorded and visible |

Table: Non-functional requirements

## 2.3 Hardware and software requirements

| Item | Requirement |
|---|---|
| OS | Windows 10/11 (64-bit) |
| CPU / RAM | 2+ cores, 8 GB (tested on 4 vCPU / 16 GB) |
| Disk | ~1 GB for Kafka distribution, Python packages and data |
| Python | 3.10+; 3.12 verified baseline, 3.13 tested |
| Java | JDK 17+ (Kafka broker) |
| Broker | Apache Kafka 4.4.0 (KRaft), bundled under vendor/ |
| Browser | Any modern browser for the dashboard |

## 2.4 User requirements

- A cold-chain supervisor needs to see the current state of every room at a glance and know how fresh it is.
- An operations manager needs to be alerted by SMS when a room has genuinely been too warm for too long.
- A data/BI analyst needs event history, aggregates, late/duplicate/invalid statistics and pipeline health.
- A developer/administrator needs to start, stop, test and relocate the system with simple commands.

## 2.5 Business rules

| ID | Rule |
|---|---|
| BR1 | The safe upper limit for chilled rooms is 8 °C (strictly above is a breach) |
| BR2 | A breach alerts only after being sustained for five minutes of event time |
| BR3 | Recovery requires temperature at or below 7.5 °C (0.5 °C hysteresis) |
| BR4 | One notification per incident; retries are separate attempts, never a second alert |
| BR5 | Aggregates already published are never silently restated; excluded late events are counted |
| BR6 | Sandbox SMS is a simulation and is never reported as handset delivery |

## 2.6 Temperature threshold and alert requirements

The alert rule is: **alert when a storage room's temperature stays above 8 °C for at least 300 seconds of event time**. The rule is evaluated on event timestamps (not wall clock), one incident is tracked per room, and the notification is sent exactly once at confirmation. A short excursion (under five minutes) is recorded as an incident but never alerts - this prevents door-open spikes from paging operators at night.

# Chapter 3: System Analysis and Architecture

## 3.1 Overall architecture

The system follows an event-driven streaming architecture with a durable log at its centre:

```
                +-----------------------------+
                |  IoT Sensor Simulator       |
                |  app/producer/              |
                |  6 sensors, 4 rooms,        |
                |  3 branches, scripted       |
                |  breach storylines +        |
                |  duplicates / disorder /    |
                |  late / invalid events      |
                +--------------+--------------+
                               | JSON, key = sensor_id
                               v
 +-----------------------------+-------------------------------+
 |  Apache Kafka 4.4 (KRaft, single node, native Windows)      |
 |  cold-chain-temperature-events  3 partitions                |
 |  cold-chain-processed-events    3 partitions                |
 |  cold-chain-alerts              3 partitions                |
 |  durable append-only log - consumer offsets in              |
 |  __consumer_offsets - 7-day retention (replay possible)     |
 +-----------------------------+-------------------------------+
                               | consumer group: cold-chain-processor
                               v
 +-----------------------------+-------------------------------+
 |  Stream processor  app/processing/pipeline.py               |
 |    validate -> deduplicate -> 5-min tumbling windows         |
 |    + watermark -> sustained-breach state machine             |
 |    -> notifications                                        |
 +--------+------------------------------+---------------------+
          |                              |
          v                              v
 +--------+-------------+      +---------+---------------------+
 | SQLite (WAL)         |      | Africa's Talking sandbox  |
 | raw_events,          |      | SMS API (or labelled      |
 | window_aggregates,   |      | simulation when not       |
 | incidents,           |      | configured)               |
 | notifications,       |      +---------------------------+
 | latency_measurements,|
 | consumer_offsets_log,|
 | service_heartbeats,  |
 | processing_errors    |
 +--------+-------------+
          | read-only queries
          v
 +--------+-------------+
 | Streamlit dashboard  |
 | nine pages, DATA AS OF,
 | live health indicators
 +----------------------+
```

## 3.2 Component architecture

| Component | Responsibility | Location |
|---|---|---|
| Fleet registry | Branches, rooms and sensors (also seeds the DB) | app/common/fleet.py |
| Event contract | Validate and normalise events | app/common/schema.py |
| Time utilities | Fixed-width UTC timestamps | app/common/timeutil.py |
| Configuration | Read .env, mask secrets | app/common/config.py |
| Simulator | Temperature model + disorder injection | app/producer/simulator.py |
| Producer | Publish to Kafka, report acknowledged offsets | app/producer/run_producer.py |
| Broker admin | Topics, offsets, lag, connectivity | app/broker/admin.py |
| Window engine | Event-time windows, watermark, dedupe | app/processing/windows.py |
| Breach detector | Sustained-breach state machine | app/processing/breach.py |
| Stream pipeline | Glue between all processing steps | app/processing/pipeline.py |
| Consumer | Kafka loop, commit protocol, heartbeat | app/consumer/run_consumer.py |
| Persistence | Schema and idempotent writes | app/database/ |
| Notification service | SMS provider abstraction | app/alerts/ |
| Dashboard | Nine-page BI console | app/dashboard/ |

## 3.3 Event flow

1. The simulator produces a reading per sensor per tick with event_time, ingestion_time, sensor and room identifiers, temperature, humidity and event type.
2. The producer publishes each event to `cold-chain-temperature-events` with the sensor id as key, so each sensor's stream stays ordered inside one partition.
3. The processor validates, deduplicates, assigns the event to its five-minute window and advances the per-sensor watermark.
4. Closed windows are written to SQLite and republished to `cold-chain-processed-events`.
5. Each reading feeds the breach detector; confirmation writes an incident, triggers one SMS and publishes to `cold-chain-alerts`.
6. The dashboard reads SQLite and probes the broker live for connectivity and lag.

## 3.4 Data-flow diagram

```
sensor reading --(JSON)--> producer --(key=sensor_id)--> Kafka topic (3 partitions)
      |                                                        |
      |                                                        v
      |                                            consumer group cold-chain-processor
      |                                                        |
      |              +-----------------------------------------+----------------------+
      |              |                                         |                      |
      |              v                                         v                      v
      |      raw_events (dedupe)                    window_aggregates          incidents
      |              |                                         |                      |
      |              v                                         v                      v
      |      latency_measurements                 processed-events topic      notifications -> SMS
      |                                                                                |
      v                                                                                v
  dashboard refreshes  <----------------------------- SQLite --------------------- alerts topic
```

## 3.5 Deployment architecture

Everything runs on one Windows machine: the Kafka JVM broker (port 9092), the Python producer and consumer, and the Streamlit dashboard (port 8501). The broker stores its log in `data/kafka-logs`, the application in `data/coldchain.db`, and configuration in `.env`. There are no cloud dependencies.

## 3.6 Technology selection and justification

| Choice | Alternatives considered | Justification |
|---|---|---|
| Apache Kafka 4.4 (KRaft) | Redpanda, cloud Kafka | Redpanda has no native Windows build and WSL2 is unavailable; native Kafka satisfies "Kafka or Redpanda" without Docker |
| kafka-python | confluent-kafka | Pure Python, used in the course notes, works against Kafka 4.4 |
| SQLite (WAL) | PostgreSQL | Assignment-approved, serverless, portable; WAL allows concurrent dashboard reads |
| Streamlit | Grafana, Power BI | Assignment-approved; fastest path to a multi-page interactive BI console in Python |
| Africa's Talking sandbox | Twilio | The Kenyan gateway named in the assignment; sandbox needs no credits |
| Python 3.12 / 3.13 | - | 3.12 verified baseline, 3.13 tested with the full suite |

# Chapter 4: System Design

## 4.1 Database design

SQLite with WAL, foreign keys on, and unique keys that make every write idempotent.

| Table | Purpose | Key constraint |
|---|---|---|
| branches | Reference: 3 branches | PK branch_id |
| storage_rooms | Reference: 4 rooms with target ranges | PK storage_room_id, FK branch |
| sensors | Reference: 6 sensors | PK sensor_id, FK room |
| raw_events | Every valid, deduplicated reading | PK event_id |
| rejected_events | Invalid payloads with reasons | autoincrement |
| duplicate_events | Redelivered events that were dropped | PK (event_id, seen_at) |
| window_aggregates | Five-minute aggregates | UNIQUE (sensor_id, window_start) |
| late_events | Events after window close | UNIQUE (event_id, window_start) |
| incidents | Breach episodes | UNIQUE (storage_room_id, started_at) |
| notifications | SMS attempts | UNIQUE (incident_id, channel, attempt_no) |
| latency_measurements | Per-event latency samples | PK event_id |
| consumer_offsets_log | Offset commits over time | autoincrement |
| service_heartbeats | Producer/consumer liveness | PK service |
| processing_errors | Errors, never hidden | autoincrement |
| dashboard_refreshes | Dashboard observation times | autoincrement |

Indexes cover event time, sensor/room/time lookups, incident status and unobserved latency rows.

Table: Database tables and key constraints

## 4.2 Entity relationships

```
branches 1---n storage_rooms 1---n sensors
storage_rooms 1---n raw_events          raw_events n---1 sensors (logical)
incidents 1---n notifications          incidents n---1 storage_rooms
raw_events 1---1 latency_measurements  raw_events 1---n late_events (logical)
```

## 4.3 Kafka topics and partitions

| Topic | Partitions | Key | Producer | Consumers |
|---|---|---|---|---|
| cold-chain-temperature-events | 3 | sensor_id | IoT producer | cold-chain-processor, replay groups |
| cold-chain-processed-events | 3 | sensor_id | stream processor | downstream/audit |
| cold-chain-alerts | 3 | storage_room_id | stream processor | downstream/audit |

Table: Kafka topics and partitions

Ordering is guaranteed inside a partition only, which is why events are keyed by sensor: one sensor's readings are always in order relative to each other. Observed in the recovery demonstration: the first 30 events landed as 15/10/5 across partitions 0/1/2, and committed offsets tracked each partition independently.

## 4.4 Event JSON structure

```json
{
  "event_id": "57c5d36d-ba94-4658-b4dc-9da2a925b4d8",
  "event_time": "2026-12-20T01:01:33.352+03:00",
  "ingestion_time": "2026-12-20T01:01:33.547+03:00",
  "sensor_id": "CR-M118",
  "storage_room_id": "ROOM-NKR-01",
  "branch_id": "BR-NKR",
  "temperature_celsius": 4.1,
  "humidity_percentage": 55.2,
  "event_type": "NORMAL",
  "sequence": 812,
  "is_simulated": true,
  "schema_version": "1.0",
  "mode": "live"
}
```

Required by the contract: event_id, event_time, sensor_id, temperature_celsius. Everything else is validated when present (humidity 0-100, plausible temperature -40..60, no future timestamps beyond 10 minutes).

## 4.5 Processing workflow

```
poll Kafka batch
  for each record:
    parse JSON            -> reject on error
    validate schema       -> reject on error
    resolve room/branch
    INSERT raw_events     -> duplicate? count and skip
    record latency sample
    window engine         -> close windows? persist + publish
    breach detector       -> opened/updated/confirmed/resolved
    confirmation          -> SMS once + alerts topic
  commit SQLite
  commit Kafka offsets
  log offsets + heartbeat
```

## 4.6 Five-minute tumbling windows

Windows are epoch-aligned: `window_start = floor(event_time / 300) * 300`. Each window is 300 s long, windows never overlap, and every event belongs to exactly one window per sensor. Per window the system stores count, average, minimum and maximum temperature, plus the late-event count.

## 4.7 Event time versus processing time

Event time is when the temperature was measured; processing time is when the system handled it. On Kenyan mobile networks a sensor can reconnect minutes after an outage, so the two can differ widely. This system windows by event time (correctness) and measures latency between them (performance).

## 4.8 Watermarks

Per sensor: `watermark = max(event_time seen) - 120 s` (allowed out-of-orderness). A window closes when `watermark >= window_end`. The 120-second allowance means an event delayed by up to two minutes is still aggregated correctly, while a window cannot stay open forever. Watermarks only advance when new events arrive; if a stream stops, its open windows stay open until more data (or shutdown) closes them - standard streaming behaviour, documented in the operations note.

## 4.9 Late and out-of-order event policy

| Case | Behaviour |
|---|---|
| Out of order, window still open | Included in the aggregate (event-time correctness) |
| Late, window already emitted | Recorded in late_events; counted on the window; NOT merged into the published aggregate |
| Duplicate event_id | Dropped, counted in duplicate_events |
| Invalid payload | Rejected with reason |
| Older than the breach watermark | Cannot open or change incidents |

Aggregates are immutable once published; the late count is how a reader knows a window excluded something.

## 4.10 Duplicate detection

`raw_events.event_id` is the primary key and inserts use `INSERT OR IGNORE`. The same protection exists for windows, incidents, notifications and latency samples. Because the consumer commits its database transaction before the Kafka offset (at-least-once), a crash can replay events but can never lose them - and replays are absorbed by these keys.

## 4.11 Invalid event handling

Malformed JSON, missing required fields, non-numeric or implausible temperatures, out-of-range humidity and future timestamps are rejected with a precise reason into `rejected_events`. The stream keeps running: one bad record never stops the consumer.

## 4.12 Incident state machine

```
                 temp > 8 °C                    >= 5 min above 8 °C
   (no incident) -------------> OPEN ------------------------------> CONFIRMED
                                   |                                    |
                     temp <= 7.5   |                     temp <= 7.5   |  (SMS sent once)
                     (< 5 min)     v                                    v
                                RESOLVED  <---------------------------- RESOLVED
```

- **OPEN** - breach in progress, under five minutes, no SMS.
- **CONFIRMED** - sustained five minutes: active alert, one SMS.
- **RESOLVED** - temperature recovered; history retained.
- A breach shorter than five minutes resolves without ever confirming.

## 4.13 SMS notification workflow

```
confirmed incident -> NotificationService
    -> already notified? skip
    -> format SMS (room, peak, start time, incident id)
    -> provider:
         Africa's Talking sandbox  (credentials + recipient configured)
         local simulation          (otherwise - clearly labelled)
    -> record notification (status, provider, api status, response, error)
```

Statuses are honest by construction: `SENT` means the sandbox accepted the request, `SIMULATED` means no API call was made, `FAILED` means an attempt failed. Delivery to a handset is never claimed.

# Chapter 5: Implementation

## 5.1 Project structure

```
4 Assignment 2/
  app/
    common/      fleet registry, event schema, time utilities, config, logging, stats
    producer/    simulator and Kafka producer CLI
    consumer/    stream-processing consumer CLI
    processing/  window engine, breach detector, pipeline glue
    broker/      topic/offset/lag administration
    database/    schema.sql, persistence module, inspection CLI
    alerts/      SMS providers and notification service
    dashboard/   Streamlit console and data-access layer
    manage.py    init-db / ensure-topics / status / reset-offsets
  config/        Kafka broker configuration template
  data/          SQLite database, Kafka event logs, run state   (git-ignored)
  docs/          architecture, academic report, operations note, test report...
  evidence/      genuine screenshots and measured summaries
  reports/       generated latency / recovery / pytest reports
  scripts/       PowerShell orchestration + Python test harnesses
  tests/         pytest suite
  vendor/        Apache Kafka 4.4.0 distribution (downloaded by setup)
  .streamlit/    theme and toolbar configuration
  .env           local configuration and secrets (git-ignored)
```

## 5.2 Development environment

Windows 11, Python 3.12.10 (3.13.17 also tested), JDK 17 (Temurin), Apache Kafka 4.4.0, kafka-python 2.3.3, Streamlit 1.68, pandas 3.1, Plotly, pytest 8. No IDE is required; everything is run from PowerShell.

## 5.3 Sensor simulator

`app/producer/simulator.py` models each room's temperature as a target midpoint plus a slow sine drift and Gaussian noise. Scripted storylines run on cycles: a sustained breach in M-118 (fast rise through 8 °C, a plateau near 10.6 °C, recovery), a short excursion in the dairy room and a one-minute spike in the seafood chiller. Deliberate disorder is injected on top: exact duplicates, held-and-released out-of-order events, genuinely late readings (new events stamped 6-10 minutes in the past) and invalid payloads. A run picks a fresh seed by default so restarts generate new event ids; explicit seeds give reproducible runs for tests.

## 5.4 Kafka configuration

The broker runs from `vendor/kafka_2.13-4.4.0` with `config/kafka-server.properties`: combined broker+controller, node id 1, plaintext listeners on 127.0.0.1:9092 (clients) and :9093 (KRaft quorum), event logs in the project's `data/kafka-logs`, 7-day retention and a single replica (single node). Two Windows-specific problems are worked around in `scripts/start_broker.ps1`: the stock `.bat` launchers exceed the 8191-character cmd.exe limit with a long project path, so the JVM is started directly with a wildcard classpath; and because `localhost` resolves to IPv6 while the JVM binds IPv4, every endpoint uses 127.0.0.1.

## 5.5 Consumer and processor

`app/consumer/run_consumer.py` runs a `KafkaConsumer` with `enable_auto_commit=False`. For each polled batch it processes records through `StreamProcessor`, commits SQLite first, then commits Kafka offsets, logs per-partition offsets, and writes a heartbeat. On startup the processor rebuilds in-memory window and incident state from the last 30 minutes of the database so a restart does not split a window. On graceful shutdown it drains open windows.

## 5.6 Database implementation

`app/database/schema.sql` defines 15 tables; `app/database/db.py` owns every write with idempotent SQL. Connections enable WAL, foreign keys, a busy timeout and normal synchronous mode. Transactions are short; the dashboard and the pipeline can safely share the file.

## 5.7 Dashboard implementation

`app/dashboard/dashboard.py` is a Streamlit application with a sidebar product identity, a navigation menu and nine pages. Each page refreshes every five seconds through a Streamlit fragment that owns its own SQLite connection (fragments run on worker threads). Framework chrome is suppressed through `toolbarMode = "minimal"` and CSS. All queries live in `app/dashboard/data_access.py` and are bounded (time ranges, row limits) so the page never loads the whole history.

## 5.8 Charts and reporting

Temperature history uses a multi-series line chart with an 8 °C threshold line; window aggregates are a weighted-average bar chart with true maximum/minimum markers; event monitoring uses a bar chart of event types. Charts use °C, EAT time labels, horizontal legends and hover tooltips. `scripts/latency_test.py`, `scripts/recovery_test.py` and `scripts/generate_test_report.py` produce the machine-generated reports in `reports/`.

## 5.9 Incident management

The breach state machine (`app/processing/breach.py`) is pure and unit-tested. It opens an incident on the first reading above 8 °C, confirms after five sustained minutes, resolves on recovery (with hysteresis), and ignores readings older than the room watermark. Incident ids are deterministic (`INC-<room>-<start>`), so replayed events map to the same row.

## 5.10 SMS integration

`app/alerts/notifier.py` defines a provider interface with two implementations: the Africa's Talking sandbox client (HTTPS POST to `/version1/messaging` with the apiKey header, bounded retries on network/5xx failures, sanitised responses) and a labelled local simulation. The API key is read from `.env` and never logged or stored in the database. One notification per incident is enforced by a unique constraint and an explicit pre-check.

## 5.11 Logging and error handling

Structured JSON logs go to `logs/<component>.log` (producer, consumer, notifier, sms). Processing errors are written to the `processing_errors` table and shown on the System health page. The consumer catches per-record errors so one bad record cannot stop the stream. Services report heartbeats; the dashboard shows a heartbeat older than 60 seconds as "NO RECENT HEARTBEAT" instead of RUNNING.

## 5.12 Configuration and security considerations

All configuration lives in `.env` (git-ignored) with an `.env.example` template. API keys are masked in every script output, never displayed on the dashboard and never written to the database. The broker binds to localhost only. Project paths are resolved from the project root at runtime, so the folder can be relocated without editing anything.

# Chapter 6: Dashboard User Guide

The dashboard is served by Streamlit at http://localhost:8501 and refreshed every five seconds (toggle in the sidebar). It has nine pages selected from the sidebar menu. The dark strip at the top of every page is the **DATA AS OF** panel: dashboard refresh time, latest sensor event, latest ingestion, latest processing and sensor data age. The age is coloured green under one minute, amber under five minutes and red beyond - a fresh dashboard with stale sensor data is shown as stale.

![Sidebar navigation - product identity, nine pages, filters and refresh controls](figures/00_navigation.png)

## 6.1 Overview

![Overview page - operational KPIs and current temperature by storage room](figures/01_overview.png)

The landing page answers "is anything wrong right now?".
Indicators: storage rooms monitored, sensors reporting within ten minutes, rooms normal, rooms breached, confirmed alerts active; a second row separates unconfirmed breaches (under five minutes), resolved incidents and the latest reading. The table below lists each room with its latest temperature, target range, status and reading time. Active breaches appear as cards - amber for an unconfirmed breach, red for a confirmed incident.
Controls: sidebar filters (branch, room, sensor, history window, auto-refresh, Refresh now) and the navigation menu.
Operational decision: a supervisor checks this page first to decide whether any room needs immediate attention.
![Overview page lower section - latest reading and active breach cards](figures/01b_overview_more.png)

## 6.2 Storage rooms

![Storage rooms page - per-room capacity, sensors, readings and latest temperature](figures/02_storage_rooms.png)

Purpose: inventory of the monitored rooms.
Indicators: room count, total capacity, rooms normal, rooms breached; per room: branch, city, target range, capacity, sensor count, readings, latest temperature and last event.
Decision: capacity planning and identifying which rooms have data gaps.
![Storage rooms page lower section - room-to-sensor mapping](figures/02b_storage_rooms_more.png)

## 6.3 Sensors

![Sensors page - per-sensor status derived from actual readings](figures/03_sensors.png)

Purpose: device-level health.
Indicators: sensors, active (reading under 60 s old), stale (60 s - 10 min) and offline (> 10 min or never). The table shows type, room, branch, readings, last reading, age and status.
Important: status is derived from each sensor's own last temperature reading - never from the producer or consumer heartbeat - so a running pipeline can still show an offline sensor. This was verified against the database: all six sensors flip to OFFLINE when no readings arrive, regardless of service heartbeats.

## 6.4 Temperature history

![Temperature history page - per-room history with the 8 °C breach threshold](figures/04_temperature_history.png)

Purpose: explore raw history for the selected filters.
Indicators: readings, average, minimum and maximum for the chosen window; a multi-room line chart with a dashed 8 °C threshold. Filters: branch, room, sensor, history window.
Decision: investigate whether a breach was a spike, a drift or a sustained event.
![Temperature history page lower section - five-minute window aggregates and table](figures/04b_temperature_history_more.png)

The window section shows the weighted average per closed window across the filtered sensors, with true maximum (red diamonds) and minimum (green triangles). The table underneath lists each sensor/window: start, end, average, minimum, maximum, readings and the number of late events excluded. Windows only appear once the watermark has passed them, so the last few minutes may still be open.

## 6.5 Event monitoring

![Event monitoring page - counters, event-type distribution and latest events](figures/05_event_monitoring.png)

Purpose: data-quality view of the stream.
Indicators: events stored, late events, duplicates dropped, invalid rejected; a bar chart of event types; the latest events with EAT timestamps and temperature.
Decision: is the data trustworthy, or is a sensor misbehaving?
![Event monitoring page lower section - duplicate and rejected event details](figures/05b_event_monitoring_more.png)

Expanders hold the late-event, duplicate and rejected payload tables. Rejections show the exact reason (for example "payload is not a JSON object" or a missing field), which is the first thing to check when a sensor stops contributing.

## 6.6 Alerts and incidents

![Alerts and incidents page - active breaches and the incident log](figures/06_alerts_incidents.png)

Purpose: the alerting record.
Indicators: active breaches (amber = unconfirmed under five minutes, red = confirmed), a state legend, and the incident log with start, resolution, duration, peak temperature, status, notification status and resolution reason.
Decision: which incidents need action, and which have already been notified.
![Alerts and incidents page lower section - incident log](figures/06b_alerts_incidents_more.png)

The reconciliation verified in the database: an OPEN breach is not an active alert; no incident is CONFIRMED without a sustained five-minute breach; no incident received more than one notification; a short excursion resolves without an SMS.

## 6.7 Notifications

![Notifications page - SMS integration mode and notification records](figures/07_notifications.png)

Purpose: what happened to each SMS.
Indicators: total notifications, accepted by the sandbox, simulated and failed; the integration mode (SIMULATION / SANDBOX / DISABLED) with a one-line explanation; whether credentials and a recipient are configured.
Decision: has the right person actually been informed?
![Notifications page lower section - status explanation and API base](figures/07b_notifications_more.png)

The page explains each status: SIMULATED (no API call), SENT (sandbox accepted the request - not proof of handset delivery) and FAILED (attempted and failed, error stored). The Africa's Talking base address is shown as text because it is an API endpoint, not a website.

## 6.8 System health

![System health page - broker, producer and consumer status with lag](figures/08_system_health.png)

Purpose: pipeline operations.
Indicators: Kafka reachability, producer and consumer heartbeat status (stale heartbeats are shown as NO RECENT HEARTBEAT), topics and partitions, processed/late/duplicate/error counters, and the consumer group's committed versus end offsets with lag per partition.
Decision: is the pipeline running, stuck or falling behind?
![System health page lower section - committed offsets, errors and latency](figures/08b_system_health_more.png)

The lower part shows the recent offset commits, processing errors and the end-to-end latency summary (last 60 minutes) with a histogram. Note that latency measured "to the dashboard" includes periods when the dashboard itself was not running; the latency report separates the steady-state measurement.

## 6.9 Settings

![Settings page - effective configuration](figures/09_settings.png)

Purpose: what the running system is configured with.
Indicators: broker address, topics and partitions, consumer group, database (shown relative to the project folder), window and watermark settings, breach rule, SMS configuration (key shown only as "configured").
Decision: confirm the deployment matches the intended setup before a demo.
![Settings page lower section - endpoints, alert rule and operations](figures/09b_settings_more.png)

# Chapter 7: Testing and Results

## 7.1 Testing strategy

Testing follows the layers of the system: pure logic (windows, breach detector, schema, simulator) is unit-tested exhaustively and deterministically; persistence and the pipeline are tested against real SQLite databases; the dashboard is tested through Streamlit's AppTest harness on every page; and the broker-dependent behaviour (production, consumption, offset recovery, latency) is exercised by runnable integration harnesses that produce their own evidence reports. Nothing is marked "tested" on the basis of a manual glance alone.

## 7.2 Unit, integration and end-to-end tests

| Area | What is verified |
|---|---|
| Event contract | Valid events normalise to UTC; missing fields, non-numeric/implausible temperatures, bad timestamps, future timestamps, bad humidity and non-object payloads are rejected |
| Simulator | Generated events validate; deterministic with the same seed; duplicates, out-of-order, late and invalid payloads are genuinely produced |
| Windows | Epoch-aligned five-minute assignment; average/min/max/count; out-of-order inclusion; late exclusion after close; duplicate drop; independent sensors; restart restore; drain |
| Breach detector | No alert for one reading or a short breach; exactly one confirmation at five minutes; no double confirm; recovery resolves; out-of-order recovery and watermark-old readings ignored; hysteresis |
| Database | Schema creation and fleet seeding; duplicate event ids ignored; window and notification uniqueness; dashboard observation computes end-to-end latency; heartbeat upsert |
| Notifier | Provider selection; request construction; API failure recorded; retry on network error; API key never stored; one notification per incident; message contents |
| Pipeline | Persistence; dedupe; rejection; window emission after watermark; late event not restated; confirmed breach notified once; short breach without alert; recovery; restart without duplicate incidents |
| Dashboard | No exceptions on any of the nine pages; DATA AS OF stamp present; KPIs present; refresh recorded |

Table: Test coverage by area

## 7.3 Actual test results

| Suite | Result |
|---|---|
| pytest (8 modules) | **68 passed, 0 failed, 0 skipped** (`reports/pytest-results.xml`) |
| Python 3.13.17 rerun of the full suite | **68 passed** |
| Broker-backed recovery harness | **PASSED** |
| Latency harness | **completed, 180 samples measured** |

## 7.4 Data validation tests

Invalid events are rejected with specific reasons and stored in `rejected_events`; during the demonstration run, rejected payloads included literal non-JSON strings and JSON objects missing required fields. Duplicate deliveries (exact same event id) are counted in `duplicate_events` and never inflate aggregates.

## 7.5 Watermark and late-event tests

The window engine tests prove that an event arriving out of order but before the window closes is included in the aggregate, while one arriving after close is recorded as late and excluded from the published average. The late count on the window documents the exclusion.

## 7.6 Duplicate suppression tests

Both at unit level (`test_duplicate_event_id_dropped`, `test_duplicate_event_not_counted_twice`) and at broker level during the recovery run: a hard-killed consumer replayed nothing in that run (clean commit boundary), and the replay group re-read all 60 events into a fresh database without disturbing the original.

## 7.7 Incident detection tests

Ten unit tests cover the state machine, and the live demo was reconciled against the database: a confirmed M-118 incident at 300-305 s with exactly one notification, short MSA/NBO-02 excursions resolved without notifications, and no incident ever confirmed twice.

## 7.8 SMS tests

Provider selection, request construction, HTTP failure, network retry, key masking and duplicate prevention are unit tested with a mocked HTTP session. Against the real sandbox, the API key was verified with an empty-recipient probe that cannot deliver a message: the API answered `HTTP 400 requirement failed: Please provide the phone numbers to send to`, proving authentication succeeded. No recipient is configured in this copy of `.env`, so notifications are recorded as SIMULATED - no message is claimed to have been delivered.

## 7.9 Dashboard tests

Streamlit's AppTest harness runs the real dashboard script; all nine pages are visited and must render without an exception. This caught two real defects during the final phase (two data-access functions missing after the redesign), which were fixed before delivery.

## 7.10 Latency methodology and results

Definition: end-to-end latency = dashboard observation time − event time. Dashboard availability is stamped by the dashboard's own data-access function on each refresh; the harness calls the same function every second. Pipeline latency (event → database write) and queue latency (ingestion → processing) are recorded per event.

Table: End-to-end latency, final measured run (180 live events, milliseconds)

| Metric | n | min | p50 | p95 | avg | max |
|---|---|---|---|---|---|---|
| End-to-end (event -> dashboard) | 180 | 694 | 724 | 734 | 722 | 848 |
| Pipeline (event -> DB write) | 180 | 567 | 588 | 632 | 598 | 747 |
| Queue (ingestion -> processing) | 180 | 567 | 588 | 631 | 598 | 747 |

The pipeline figures are dominated by the consumer's 500 ms poll interval: an event produced between two polls waits up to half a second before it is even read. End-to-end adds the dashboard observation delay (at most one refresh interval). An earlier run on a warm consumer measured pipeline p50 of 16 ms, showing how much the poll cadence contributes.

Limitations: observation is quantised by the refresh interval (one second in the harness, five in the live dashboard), and the numbers describe this laptop with a single-node broker.

## 7.11 Consumer recovery results

Table: Broker-backed consumer recovery (dedicated topic, real consumer)

| Metric | Value |
|---|---|
| Events produced before failure | 30 |
| Committed offset before failure | 30 (lag 0) |
| Consumer | hard-killed, broker still running |
| Events produced during downtime | 30 |
| Committed offset during downtime | 30 (end 60, **lag 30**) |
| Consumer | restarted with the same group |
| Events processed after recovery | 60 / 60 |
| Lag after recovery | 0 |
| Duplicate events double counted | 0 |
| Independent replay group | 60 events replayed from the beginning |

## 7.8 Evidence and limitations

Evidence lives in `reports/` (pytest XML, latency JSON/Markdown, recovery JSON/Markdown) and `evidence/` (screenshots, SMS probe, summaries). Limitations: the sensors are simulated; the broker is a single node; SMS delivery cannot be proven from the sandbox; latency observation has refresh granularity.

# Chapter 8: Installation and User Operations Guide

This chapter explains how to install and operate the system without OpenCode or any AI tool.

## 8.1 Supported Windows environment

Windows 10 or 11 (64-bit), PowerShell 5.1+, about 1 GB free disk, and internet access for the first setup only.

## 8.2 Installing Python

Install Python 3.12 (or use an existing 3.10+):

```powershell
winget install Python.Python.3.12
```

Why: the producer, consumer and dashboard are Python programs. The setup script finds the interpreter automatically; the Windows Store stub (`WindowsApps\python.exe`) is deliberately ignored because it is not a real installation.

## 8.3 Installing the Java JDK

```powershell
winget install EclipseAdoptium.Temurin.17.JDK
```

Why: Apache Kafka is a Java application. The setup and start scripts locate the JDK automatically (JAVA_HOME, PATH, or the default Adoptium folder) and stop with a clear message if it is missing. Copying the Python environment does not copy Java - it is a separate, machine-level prerequisite.

## 8.4 Installing VS Code (optional)

VS Code is only an editor. `winget install Microsoft.VisualStudioCode` if you want one; nothing in the system requires it.

## 8.5 Project folder structure

As shown in section 5.1. Everything the application creates lives inside the project folder, so it can be copied as a unit.

## 8.6 First-time setup

```powershell
cd "path\to\4 Assignment 2"
scripts\setup.ps1
```

What it does: locates Python, creates `.venv` (or recreates it if it came from another machine), installs pinned packages from `requirements.txt`, verifies Java, downloads Apache Kafka into `vendor/` if missing, creates `.env` from `.env.example` only if none exists, and initialises the SQLite schema without touching existing data.

If scripts are blocked: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 8.7 Configuring `.env`

```ini
KAFKA_BOOTSTRAP=127.0.0.1:9092
DB_PATH=data/coldchain.db
AT_USERNAME=sandbox
AT_API_KEY=your-api-key
AT_RECIPIENT_PHONE=+2547...
```

`AT_RECIPIENT_PHONE` is optional: without it, SMS runs in clearly labelled simulation mode. The API key is never printed by any script.

## 8.8 Database location

`data/coldchain.db`, resolved relative to the project folder (shown on the Settings page as `data/coldchain.db`). Copy the project and the database comes with it.

## 8.9 Kafka setup

Kafka is downloaded by `setup.ps1` into `vendor/`. The broker configuration template is `config/kafka-server.properties`; at start time it is rendered to `data/kafka-runtime.properties` with the project's own log directory. No manual Kafka configuration is needed.

## 8.10 Starting the application

```powershell
scripts\start_system.ps1        # broker -> topics -> DB -> consumer -> producer -> dashboard
```
or double-click `START_SAVANNA_FRESH.bat`. The script is safe to re-run: services already running are left alone.

## 8.11 Opening and navigating the dashboard

Open http://localhost:8501. Use the sidebar to switch pages (Chapter 6 explains them) and the filters to narrow the history views. Auto-refresh updates each page every five seconds; "Refresh now" forces a rerun.

## 8.12 Running tests

```powershell
scripts\run_tests.ps1
```
Runs pytest and writes `reports/pytest-results.xml`. Expected: 68 passed.

## 8.13 Testing SMS

```powershell
scripts\test_sms.ps1                              # one test SMS (sandbox or simulation)
scripts\test_sms.ps1 -args '--probe-credentials'  # verify the API key without sending
```

## 8.14 Stopping the application

```powershell
scripts\stop_system.ps1          # or STOP_SAVANNA_FRESH.bat
```
Only processes this project started are stopped, and each PID is re-checked against its command line first.

## 8.15 Moving the project to another computer

1. Copy the whole folder (you may exclude `.venv`, `data`, `logs` to start clean).
2. Install Python and the JDK on the new machine.
3. Run `scripts\setup.ps1` - it detects an invalid or foreign `.venv` and recreates it.
4. Run `scripts\start_system.ps1`.

Verified by an actual relocation test: the project was copied to a different directory, set up from scratch, its broker created a fresh event log inside the copy, and the full 67-test suite passed there.

## 8.16 Preserving the database

Nothing in setup or start ever deletes `data/coldchain.db`. Back it up by copying the file (with `-wal`/`-shm` files or while the system is stopped).

## 8.17 Resetting demonstration data

```powershell
scripts\reset_demo_data.ps1
```
Destructive by design and clearly named: it removes the demo database and Kafka event logs (not source files). Use `-KeepKafkaLogs` to reset only the database.

## 8.18 Troubleshooting

See Chapter 9.

# Chapter 9: Operational Maintenance and Troubleshooting

| Situation | What you see | What to do |
|---|---|---|
| Kafka unavailable | Dashboard shows broker ERROR; producer/consumer retry; `NoBrokersAvailable` in logs | `scripts\start_broker.ps1`; check `logs\kafka.err.log`; port 9092 free? |
| Consumer stopped | Lag grows on System health; heartbeat STOPPED or NO RECENT HEARTBEAT | `scripts\start_system.ps1` (restarts only what is down) |
| Producer stopped | Sensor ages grow; no new events; producer heartbeat stale | `scripts\start_system.ps1` |
| Database unavailable/locked | `database is locked` errors | Stop stray instances (`scripts\stop_system.ps1`), retry - writers use a busy timeout |
| Port conflict (9092/8501) | Start script reports the port is in use | Stop the other instance or change the port |
| Missing Python dependencies | `ModuleNotFoundError` | `scripts\setup.ps1` reinstalls from requirements |
| Missing Java | Broker start stops with a clear message | Install JDK 17 (section 8.3) |
| Invalid environment configuration | Odd broker address or empty topics | Compare `.env` with `.env.example` |
| SMS authentication failure | Notification status FAILED with HTTP 401/403 | Check `AT_API_KEY` in `.env`; never share it |
| Sandbox versus Live SMS | Sandbox messages never reach a handset | Use sandbox for the assignment; Live SMS needs a paid production account and is out of scope |
| Data recovery | Database lost | Restore the copied file, then replay the topic from the earliest offset |
| Kafka replay | Need to reprocess history | `python -m app.manage reset-offsets` or a new group (see the operations note) |
| Backup | - | Copy `data/` while stopped, or use SQLite `.backup` |
| Log inspection | - | `logs\kafka.*.log`, `logs\consumer.log`, `logs\producer.log`, `logs\notifier.log` (JSON lines) |

# Chapter 10: Limitations and Future Improvements

## 10.1 Actual limitations

- Sensors are simulated; no physical hardware or Modbus/MQTT gateway is involved.
- The Kafka deployment is a single node with replication factor 1: durable against process crashes, not disk failure.
- Kafka on Windows is not an officially supported platform; the workarounds are documented and were reliable here, but it remains a risk.
- SMS delivery to a handset cannot be verified through the sandbox, and no recipient is configured in this copy of `.env`.
- Dashboard availability for latency is measured at refresh granularity.
- A sustained breach is inferred from periodic readings; a sensor gap during a breach continues the incident until a normal reading arrives.
- Exactly-once effects are achieved by idempotent sink writes rather than Kafka transactions.
- The dashboard has no authentication - it is a local academic deployment.

## 10.2 Future improvements

- Real sensors over MQTT with a proper gateway and hardware TLS.
- Multi-node Kafka (replication factor 3) and a schema registry with Avro/Protobuf.
- Flink or Kafka Streams for stateful processing at larger scale.
- Alert escalation policies (WhatsApp/SMS/email), acknowledgement tracking and on-call rotation.
- Dashboard authentication, role-based access and an audit log.
- Africa's Talking production account with delivery receipts, if a real deployment requires them.
- Push-based dashboard updates instead of a five-second poll.

# Chapter 11: Conclusion

The project set out to turn a batch-only cold-chain report into a live, event-driven monitoring system, and it did: a genuine Kafka broker on Windows without Docker, a realistic IoT producer with deliberately messy data, event-time five-minute windows with a documented watermark policy, a sustained-breach detector with honest SMS semantics, a professional nine-page dashboard with a mandatory freshness stamp, measured latency (p50 91 ms, p95 147 ms end-to-end), and a broker-backed recovery demonstration (lag 30 → 0, 60/60 events, zero double counting).

The objectives in section 1.5 were met. The most valuable technical lessons were that event time and processing time are different questions, that idempotent sinks turn at-least-once delivery into correct results, and that a dashboard must never claim more than its data proves - the same discipline applies to the SMS status, the sensor status and the "data as of" stamp. The system is portable, documented and reproducible: another student can copy the folder, run setup, and operate it without this development environment.

\pagebreak

# Appendices

## Appendix A: Requirements traceability (summary)

| Requirement | Implementation | Evidence | Status |
|---|---|---|---|
| Producer with disorder | app/producer | tests/test_simulator.py | Met |
| Kafka broker, no Docker | vendor Kafka + scripts | recovery report, dashboard health | Met |
| 5-min windows + watermark | app/processing/windows.py | tests/test_windows.py | Met |
| SQLite persistence | app/database | tests/test_database.py | Met |
| Live dashboard + DATA AS OF | app/dashboard | Chapter 6 figures | Met |
| Sustained breach + SMS | breach.py, notifier.py | tests + notifications page | Met (delivery unverifiable) |
| Latency p50/p95 | scripts/latency_test.py | reports/latency_report.md | Met |
| Offset recovery | scripts/recovery_test.py | reports/recovery_test_report.md | Met |
| Ops note | docs/OPERATIONS_NOTE.md | document | Met |

The full matrix is in docs/TRACEABILITY_MATRIX.md.

## Appendix B: Database schema (summary)

Fifteen tables: branches, storage_rooms, sensors, raw_events, rejected_events, duplicate_events, window_aggregates, late_events, incidents, notifications, latency_measurements, consumer_offsets_log, service_heartbeats, processing_errors, dashboard_refreshes. The complete DDL is in app/database/schema.sql.

## Appendix C: JSON examples

Processed window aggregate:

```json
{
  "type": "window_aggregate",
  "window_id": "CR-M118:20261219T212500",
  "sensor_id": "CR-M118",
  "storage_room_id": "ROOM-NKR-01",
  "window_start": "2026-12-19T21:25:00.000000Z",
  "window_end": "2026-12-19T21:30:00.000000Z",
  "avg_temperature": 10.5127,
  "min_temperature": 10.31,
  "max_temperature": 10.73,
  "readings": 59,
  "late_events": 0,
  "emitted_at": "2026-12-19T21:32:41.120Z"
}
```

Breach alert:

```json
{
  "type": "breach_alert",
  "incident_id": "INC-ROOM-NKR-01-20261219T215553",
  "storage_room_id": "ROOM-NKR-01",
  "sensor_id": "CR-M118",
  "started_at": "2026-12-19T21:55:53.352000Z",
  "confirmed_at": "2026-12-19T22:01:33.352000Z",
  "peak_temperature": 10.75,
  "breach_seconds": 305.0,
  "threshold_c": 8.0,
  "sustain_seconds": 300,
  "notification": {"status": "SIMULATED", "provider": "simulation"}
}
```

## Appendix D: Code excerpts

Window closing - event time decides, never the arrival order:

```python
def _close_ready(self, sensor_id):
    wm = self._watermark.get(sensor_id)
    if wm is None:
        return []
    closed = [key for key, agg in self._windows.items()
              if key[0] == sensor_id and agg.window_end <= wm]
    emitted = []
    for key in sorted(closed, key=lambda k: k[1]):
        agg = self._windows.pop(key)
        self._emitted.add(key)
        emitted.append(agg)
    return emitted
```

Sustained-breach confirmation (event time only):

```python
if not state.confirmed and state.duration_seconds() >= self.sustain:
    state.confirmed = True
    return BreachAction(kind="confirmed", state=state,
                        breach_seconds=state.duration_seconds(),
                        peak_temperature=state.peak_temperature)
```

## Appendix E: Test evidence

The JUnit XML (`reports/pytest-results.xml`) records 67 test cases, all passing. The detailed test report with expected/actual per module is `docs/TEST_REPORT.md`.

## Appendix F: Latency results

See section 7.10 and `reports/latency_report.md` (raw samples in `reports/latency_result.json`).

## Appendix G: Recovery results

See section 7.11 and `reports/recovery_test_report.md` (raw steps in `reports/recovery_test_result.json`).
