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
