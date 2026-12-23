# Savanna Fresh Cold-Chain Monitor
### BIT 2401 Advanced Business Intelligence - Assignment 2 (Week 9 Lab 3)
**Real-Time IoT Pipeline with Live Dashboard and SMS Alert - Option B**

A complete, locally runnable real-time BI pipeline for Savanna Fresh's refrigerated
storage rooms: simulated IoT temperature sensors -> Apache Kafka -> event-time stream
processing with watermarks -> SQLite -> live Streamlit dashboard, with sustained-breach
detection and Africa's Talking SMS alerting.

> All sensor data is **simulated** for an academic lab. No real hardware is involved.

---

## 1. Overview

| Piece | What it does |
|---|---|
| **Producer** (`app/producer`) | Emits JSON temperature events for 3 branches, 4 storage rooms and 6 sensors. Injects duplicates, out-of-order, late and invalid events on purpose. |
| **Broker** (`vendor/kafka_*`) | Real Apache Kafka 4.4 in KRaft mode, running natively on Windows - no Docker, no ZooKeeper. Three topics x 3 partitions, keyed by sensor id. |
| **Stream processing** (`app/processing`) | 5-minute event-time tumbling windows, watermark = max event time - 120 s, late events recorded but never restated, duplicate event ids dropped. |
| **Breach detection** (`app/processing/breach.py`) | > 8 °C sustained for 5 minutes of event time -> one alert per incident; recovery resolves it. |
| **Storage** (`app/database`) | SQLite (WAL) with raw events, window aggregates, incidents, notifications, latency samples and consumer offsets. |
| **Dashboard** (`app/dashboard`) | Nine-page Savanna Fresh BI console (Overview, Storage rooms, Sensors, Temperature history, Event monitoring, Alerts & incidents, Notifications, System health, Settings) with a mandatory `DATA AS OF` stamp. Framework chrome is suppressed; it presents as the product, not as Streamlit. |
| **Alerting** (`app/alerts`) | Africa's Talking sandbox SMS via HTTPS, with a clearly labelled simulation fallback. Never claims handset delivery. |

## 2. Scenario

Savanna Fresh Foods runs cold storage in Nairobi, Nakuru and Mombasa. A cold room
that silently drifts above 8 °C spoils stock within hours (the Week 8 cold-room
outage). This pipeline detects a **sustained** breach - not a single hot reading -
and raises an SMS alert while the produce can still be saved.

## 3. Features

- Real Kafka broker with topics, partitions, consumer groups, committed offsets, replay.
- Partitioning by `sensor_id` so a sensor's readings stay ordered.
- Event-time processing with a documented watermark and allowed-lateness policy.
- Exactly-once effects in the sink: SQLite `event_id` primary key + `INSERT OR IGNORE`
  over an at-least-once Kafka consumer.
- Sustained-breach state machine with hysteresis, duplicate-notification prevention
  and incident resolution.
- Latency instrumentation (event -> processing -> DB -> dashboard) with p50/p95.
- Broker-backed consumer failure/recovery test and an independent replay group.
- 68 automated tests; full audit trail in `reports/` and `evidence/`.

## 4. Architecture

```
IoT Sensor Simulator (app/producer)
        |  JSON events, key = sensor_id
        v
Apache Kafka 4.4 (KRaft, native Windows)  topics: cold-chain-temperature-events (3 partitions)
        |                                        cold-chain-processed-events
        |                                        cold-chain-alerts
        v
Stream processor (app/processing, consumer group cold-chain-processor)
   validate -> dedupe -> tumbling windows + watermark -> breach state machine
        |                                   |
        v                                   v
SQLite database (app/database)        Africa's Talking sandbox SMS
        |                            (or clearly labelled simulation)
        v
Streamlit dashboard (app/dashboard)
```

A detailed diagram and component responsibilities are in `docs/ARCHITECTURE.md`.

## 5. Technology stack

- Python 3.12, `kafka-python` 2.3 client, Apache Kafka 4.4.0 (KRaft, Java 17)
- SQLite (WAL), Streamlit 1.68, Plotly, pandas
- Africa's Talking sandbox Messaging API
- pytest

## 6. Installation

Prerequisites: Windows 10/11, internet access for the first setup.

1. Install Python 3.10+ and a JDK 17+ if you do not have them:
   ```powershell
   winget install Python.Python.3.12
   winget install EclipseAdoptium.Temurin.17.JDK
   ```
2. From the project root, run setup once - **double-click `SETUP_SAVANNA_FRESH.bat`**, or:
   ```powershell
   scripts\setup.ps1
   ```
   The script creates `.venv`, installs requirements, downloads and extracts
   Kafka into `vendor/`, creates `.env` from `.env.example` and initialises the database.
3. Edit `.env` (see below).

If PowerShell refuses to run scripts, either use the `.bat` launchers
(`SETUP_SAVANNA_FRESH.bat`, `START_SAVANNA_FRESH.bat`, `STOP_SAVANNA_FRESH.bat`),
which bypass the policy automatically, or allow scripts for your user once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## 7. Configuration (`.env`)

| Variable | Meaning |
|---|---|
| `KAFKA_BOOTSTRAP` | broker address, default `127.0.0.1:9092` |
| `DB_PATH` | SQLite file, default `data/coldchain.db` |
| `CONSUMER_GROUP` | stream processor group, default `cold-chain-processor` |
| `WINDOW_SECONDS` / `ALLOWED_OUT_OF_ORDERNESS_SECONDS` | 300 / 120 |
| `TEMPERATURE_THRESHOLD_C` / `BREACH_SUSTAIN_SECONDS` | 8.0 / 300 |
| `AT_USERNAME` | Africa's Talking username (`sandbox`) |
| `AT_API_KEY` | sandbox API key (**never commit**) |
| `AT_RECIPIENT_PHONE` | authorised recipient; empty = local simulation |
| `AT_BASE_URL` | `https://api.sandbox.africastalking.com` |
| `SMS_ENABLED` | set `false` to force the simulation |

`.env` is git-ignored. `.env.example` holds placeholders only.

## 8. Start and stop

```powershell
scripts\start_system.ps1        # broker -> topics -> DB -> consumer -> producer -> dashboard
scripts\stop_system.ps1         # stops only what these scripts started
```
Dashboard: <http://localhost:8501>

Options: `scripts\start_system.ps1 -BackfillMinutes 30 -Interval 2 -Scenario mixed -Seed 7`,
`-NoProducer`, `-NoDashboard`. `scripts\stop_system.ps1 -KeepBroker` leaves Kafka running.

> Manage services with these scripts. The broker and dashboard are also detected by port,
> but the consumer and producer are tracked by PID in `data\run\state.json`: if you started
> them by hand, stop them before running `start_system.ps1` to avoid a second instance.

## 9. Tests

```powershell
scripts\run_tests.ps1           # full unit/integration suite -> reports\pytest-results.xml
```

## 10. Demonstrating the alert

The `mixed` scenario keeps a 15-minute storyline running for `ROOM-NKR-01`:
4 min normal -> fast rise through 8 °C -> plateau ~10.6 °C -> recovery.
Because an alert needs 5 sustained minutes, the incident confirms mid-plateau
and the SMS notification is recorded once (open the **Alerts** tab).
A shorter excursion in `ROOM-NBO-02` and a spike in `ROOM-MSA-01` never alert.

To test the SMS path:
```powershell
scripts\test_sms.ps1                  # uses the sandbox if configured, else simulation
scripts\test_sms.ps1 -args '--probe-credentials'   # verifies the API key without sending
```

## 11. Demonstrating recovery

```powershell
scripts\run_recovery_test.ps1
```
It kills the real consumer mid-stream, keeps producing, shows the lag grow, restarts
the consumer and verifies every event is processed exactly once (report:
`reports\recovery_test_report.md`).

Latency measurement: `scripts\run_latency_test.ps1` (broker + consumer must be running)
-> `reports\latency_report.md`.

## 12. Troubleshooting

| Symptom | Fix |
|---|---|
| `NoBrokersAvailable` | Kafka is not running - `scripts\start_broker.ps1`; check `logs\kafka.err.log`. |
| Broker takes long to start | First start formats KRaft storage; later starts are faster. |
| `database is locked` | A pipeline process holds the write lock; stop stray consumers (`scripts\stop_system.ps1`) and retry. |
| Dashboard empty | Start the producer; the dashboard reads only real data. |
| `localhost` connects but hangs | Use `127.0.0.1` - Windows may resolve localhost to IPv6 first. |
| Port 9092/8501 busy | Another broker/dashboard is running; stop it or change the port. |
| `streamlit` not recognised | Use the venv: `scripts\start_system.ps1` handles this. |

## 13. Project layout

```
app/            application code (producer, consumer, processing, database, alerts, dashboard, broker, common)
config/         Kafka broker configuration template
data/           runtime data: SQLite DB, Kafka event logs, run state   (git-ignored)
docs/           architecture, operations note, test report, traceability, academic report
evidence/       captured screenshots and logs
reports/        generated latency/recovery/test reports
scripts/        PowerShell + Python orchestration and test harnesses
tests/          pytest suite
vendor/         Kafka distribution (downloaded by setup.ps1)
.venv/          Python virtual environment
```

## 14. Documentation index

| Document | Location |
|---|---|
| Architecture & data flow | `docs/ARCHITECTURE.md` |
| Academic assignment report | `docs/ACADEMIC_REPORT.md` |
| One-page operations note | `docs/OPERATIONS_NOTE.md` |
| Latency report | `docs/LATENCY_REPORT.md` (raw: `reports/latency_report.md`) |
| Test report | `docs/TEST_REPORT.md` |
| Requirements register | `docs/REQUIREMENTS_REGISTER.md` |
| Traceability matrix | `docs/TRACEABILITY_MATRIX.md` |
| UI/UX independence note | `docs/UI_UX_NOTE.md` |
| Screenshots & measured evidence | `evidence/` |

---

# CAT 2 Capstone Extension (BIT 2401)

This repository is the official CAT 2 development system: the verified Assignment 2 cold-chain system **plus** an analytical BI plane, a governed semantic layer, governance controls and a business-value model. The original streaming behaviour is unchanged.

## Quick start for the capstone analytics

```powershell
# 1. dependencies (venv already created by setup)
.\.venv\Scripts\python.exe -m app.manage init-db          # adds new tables idempotently
.\.venv\Scripts\python.exe scripts\generate_reference_data.py  # SYNTHETIC commercial data
.\.venv\Scripts\python.exe -m app.analytics.build          # ELT: Bronze -> Silver -> Gold + DQ + reconciliation
.\.venv\Scripts\python.exe -m app.analytics.metrics compile # semantic layer views
.\.venv\Scripts\python.exe -m app.analytics.metrics query M-01
.\.venv\Scripts\python.exe -m app.analytics.docsgen        # lineage + data catalogue
.\.venv\Scripts\python.exe scripts\roi_model.py            # ROI, sensitivity, Monte Carlo
.\.venv\Scripts\python.exe scripts\fairness_assessment.py
.\.venv\Scripts\python.exe -m pytest -m "not integration"  # 116 tests
```

The Streamlit dashboard (`app\dashboard\dashboard.py`) gains one additive "Business KPIs" page; the nine original pages are unchanged.

## Capstone structure

| Area | Where |
|---|---|
| Analytical warehouse (38 models) | `app/analytics/models/`, runner `app/analytics/build.py` |
| Semantic layer + KPI dictionary | `metrics/metrics.yml`, `app/analytics/metrics.py`, `docs/capstone/KPI_DICTIONARY.md` |
| Governance controls | `app/analytics/governance.py`, `docs/capstone/GOVERNANCE_ETHICS_ANNEX.md` |
| Data protection, fairness, charter | `docs/capstone/governance/` |
| Business value, ROI, change | `docs/capstone/BUSINESS_VALUE.md`, `BUSINESS_CASE.md`, `ADKAR_PLAN.md` |
| Maturity audit & target architecture | `docs/capstone/MATURITY_AUDIT.md`, `TARGET_ARCHITECTURE.md` |
| Consolidated capstone report (PDF) | `docs/capstone/CAPSTONE_REPORT.pdf` |
| Data model, lineage, catalogue | `docs/analytics/` |

## Honest status

- All sensor and commercial data is **simulated or synthetic** - not Savanna Fresh actuals.
- Power BI (DEC-02) and predictive analytics (DEC-04) are deferred pending lecturer confirmation.
- The repository is **not published** until the secret scan and content review are approved by the owner.

