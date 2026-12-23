# Architecture - Savanna Fresh Cold-Chain Monitoring

## 1. Purpose

This document describes the architecture that was actually built for the
BIT 2401 Assignment 2 (Week 9 Lab 3) real-time IoT pipeline, Option B:
Savanna Fresh cold-chain temperature monitoring.

## 2. Logical architecture

```
                     +-----------------------------+
                     |  IoT Sensor Simulator       |
                     |  app/producer/simulator.py  |
                     |  6 sensors, 4 rooms,        |
                     |  3 branches, scripted       |
                     |  breach storylines +        |
                     |  duplicates / disorder /    |
                     |  late / invalid events      |
                     +--------------+--------------+
                                    | JSON, key = sensor_id
                                    v
     +------------------------------+-------------------------------+
     |  Apache Kafka 4.4 (KRaft, single node, native Windows)       |
     |  cold-chain-temperature-events  3 partitions                 |
     |  cold-chain-processed-events    3 partitions                 |
     |  cold-chain-alerts             3 partitions                 |
     |  durable append-only log, consumer-group offsets in           |
     |  __consumer_offsets, 7 day retention (replay possible)         |
     +------------------------------+-------------------------------+
                                    | consumer group: cold-chain-processor
                                    v
     +------------------------------+-------------------------------+
     |  Stream processor  app/processing/pipeline.py                |
     |                                                              |
     |  validate (schema.py)                                        |
     |  deduplicate (event_id)                                      |
     |  5-min tumbling windows + watermark (windows.py)             |
     |  sustained-breach state machine (breach.py)                  |
     |  notifications (alerts/notifier.py)                          |
     +--------+------------------------------+----------------------+
              |                              |
              v                              v
     +--------+-------------+      +---------+-------------------+
     | SQLite (WAL)         |      | Africa's Talking sandbox  |
     | app/database/        |      | SMS API (or labelled      |
     | raw_events,          |      | simulation when not       |
     | window_aggregates,   |      | configured)               |
     | incidents,           |      +--------------------------+
     | notifications,       |
     | latency_measurements,|
     | consumer_offsets_log,|
     | service_heartbeats,  |
     | processing_errors    |
     +--------+-------------+
              | read-only queries
              v
     +--------+-------------+
     | Streamlit dashboard  |
     | app/dashboard/       |
     | 9 pages, DATA AS OF  |
     | stamp, live health   |
     +----------------------+
```

## 3. Components and responsibilities

| Component | Location | Responsibility |
|---|---|---|
| Fleet registry | `app/common/fleet.py` | Single source of truth for branches, rooms and sensors (also seeds the DB). |
| Event contract | `app/common/schema.py` | Validation and normalisation of every JSON event; rejects malformed payloads. |
| Time utilities | `app/common/timeutil.py` | All timestamps normalised to fixed-width UTC ISO strings so SQLite text ordering equals chronological ordering. |
| Configuration | `app/common/config.py` | Reads `.env`; secrets only from environment; masked in every output. |
| Simulator | `app/producer/simulator.py` | Realistic temperature model, scripted storylines, deliberate disorder injection. |
| Producer CLI | `app/producer/run_producer.py` | Publishes events to Kafka (key = sensor_id); backfill, live and burst modes. |
| Broker admin | `app/broker/admin.py` | Topic creation, partition/offset/lag inspection, TCP health probe. |
| Window engine | `app/processing/windows.py` | Pure event-time tumbling-window engine with watermarks, lateness policy and dedupe. |
| Breach detector | `app/processing/breach.py` | Pure sustained-breach state machine (5 min above 8 °C, hysteresis on recovery). |
| Stream pipeline | `app/processing/pipeline.py` | Glue: Kafka record -> validation -> windows -> breach -> SQLite -> output topics -> SMS. |
| Consumer CLI | `app/consumer/run_consumer.py` | Kafka consumer loop, at-least-once commit protocol, heartbeat, graceful drain. |
| Persistence | `app/database/db.py`, `schema.sql` | Schema, idempotent writes, duplicate protection, latency and offset logging. |
| Notification service | `app/alerts/notifier.py` | Pluggable SMS provider (Africa's Talking sandbox or labelled simulation), one notification per incident. |
| Dashboard | `app/dashboard/dashboard.py`, `data_access.py` | Nine-page BI console reading the real database; records dashboard availability for latency. |
| Management CLI | `app/manage.py` | init-db, ensure-topics, status, reset-offsets. |

## 4. Data flow

1. The simulator emits a JSON event per sensor per tick with `event_id`,
   `event_time`, `ingestion_time`, `sensor_id`, `storage_room_id`, `branch_id`,
   `temperature_celsius`, `humidity_percentage`, `event_type`, `is_simulated`
   and `mode` (live/backfill).
2. The producer publishes to `cold-chain-temperature-events` keyed by
   `sensor_id`, so each sensor's readings stay ordered within one partition.
3. The stream processor validates, deduplicates by `event_id`, assigns the
   event to its event-time window and advances the per-sensor watermark.
   Windows are emitted when the watermark passes their end.
4. Each reading is also fed to the breach detector. A confirmed breach creates
   an incident row, triggers exactly one SMS notification and emits an alert
   event to `cold-chain-alerts`. Recovery resolves the incident.
5. Window aggregates are written to `window_aggregates` and forwarded to
   `cold-chain-processed-events`.
6. The dashboard reads only from SQLite (plus live broker probes for health
   and lag) and stamps `DATA AS OF` on every page.

## 5. Delivery semantics and idempotency

The processor commits the SQLite transaction **before** committing the Kafka
offset (at-least-once). A crash can therefore replay a batch but can never
lose one. Replays are harmless because:

- `raw_events.event_id` is a primary key and inserts use `INSERT OR IGNORE`;
- `window_aggregates` is unique on `(sensor_id, window_start)`;
- `incidents` is unique on `(storage_room_id, started_at)` with deterministic
  incident ids;
- `notifications` is unique on `(incident_id, channel, attempt_no)`, and the
  notification service refuses to notify an incident twice;
- `latency_measurements.event_id` is a primary key.

## 6. Event-time semantics

- Window assignment: `window_start = floor(event_time / 300 s)`.
- Watermark per sensor: `max_event_time_seen - 120 s`.
- A window closes when `watermark >= window_end`.
- Events for a closed window are recorded in `late_events` and counted on the
  aggregate (`late_events`) but never merged into a published aggregate.
- Duplicate event ids are dropped before any of the above.

## 7. Broker deployment (Windows, no Docker)

Redpanda is a single binary on Linux/macOS only, and WSL2 is not installed on
this machine (enabling it would change Windows features and require a reboot).
Apache Kafka itself runs on Windows in KRaft mode with a JDK 17, which is what
this project uses: real Kafka, no Docker, no ZooKeeper, no cloud.

Two Windows-specific issues are handled in `scripts/start_broker.ps1`:

1. The stock `kafka-server-start.bat` exceeds the 8191-character cmd.exe limit
   with a long project path, so the JVM is started directly with a wildcard
   classpath (`libs\*`).
2. `localhost` resolves to IPv6 `::1` first on Windows while the JVM binds
   IPv4, so the broker advertises `127.0.0.1` and all clients use it.

## 8. Dashboard

The Streamlit dashboard is the only user-facing component. Framework chrome
(toolbar, Deploy button, menu, footer) is suppressed where Streamlit allows it
(`toolbarMode = "minimal"` plus CSS), typography is fixed to the Segoe UI /
Arial / Inter family, and every control is a working application control.
Pages: Overview, Storage rooms, Sensors, Temperature history, Event monitoring,
Alerts & incidents, Notifications, System health, Settings.
