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
