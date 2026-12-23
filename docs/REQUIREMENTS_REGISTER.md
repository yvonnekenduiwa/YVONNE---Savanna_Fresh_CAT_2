# Requirements Register

This register records the requirements driving the project, including
requirements added after implementation started. Status values: Implemented,
Partially implemented, Not verifiable in this environment.

## A. Assignment requirements (BIT 2401 - Week 9 Lab 3, Option B)

| ID | Requirement | Status | Where |
|---|---|---|---|
| A1 | Python producer emitting JSON IoT events (event_time, entity id, temperature) with deliberate out-of-order and late events | Implemented | `app/producer/` |
| A2 | Kafka-compatible broker (Kafka or Redpanda), no Docker | Implemented (Apache Kafka 4.4, KRaft, native Windows) | `scripts/start_broker.ps1`, `config/kafka-server.properties` |
| A3 | 5-minute tumbling-window processing with watermark-based late handling | Implemented | `app/processing/windows.py` |
| A4 | Aggregates (avg/min/max/count) written to SQLite | Implemented | `app/database/` |
| A5 | Live dashboard with visible "data as of" stamp | Implemented | `app/dashboard/` |
| A6 | Breach rule: > 8 °C sustained 5 min -> SMS via Africa's Talking sandbox | Implemented; sandbox API request path verified to the credential level; real SMS delivery not verifiable (no recipient configured, sandbox simulates delivery) | `app/processing/breach.py`, `app/alerts/` |
| A7 | Measure end-to-end latency (event_time -> dashboard), report p50/p95 | Implemented | `scripts/latency_test.py`, `reports/latency_report.md` |
| A8 | Kill and restart the consumer to demonstrate offset recovery | Implemented | `scripts/recovery_test.py`, `reports/recovery_test_report.md` |
| A9 | Architecture diagram | Implemented | `docs/ARCHITECTURE.md` |
| A10 | 1-page operations note (broker failure, replay strategy) | Implemented | `docs/OPERATIONS_NOTE.md` |

## B. Data-quality requirements

| ID | Requirement | Status | Where |
|---|---|---|---|
| B1 | Handle duplicates without double counting | Implemented | `event_id` primary key, `duplicate_events` |
| B2 | Handle out-of-order events within allowed lateness | Implemented | `TumblingWindowEngine` |
| B3 | Record events too late for their window | Implemented | `late_events` table |
| B4 | Reject invalid / incomplete events | Implemented | `app/common/schema.py`, `rejected_events` |
| B5 | Partition by sensor/room key | Implemented | producer key = `sensor_id` |
| B6 | Document how late events affect already-computed aggregates | Implemented | `docs/ARCHITECTURE.md` section 6 |

## C. Security and reliability

| ID | Requirement | Status | Where |
|---|---|---|---|
| C1 | No hardcoded credentials | Implemented | `.env` (git-ignored), `.env.example` |
| C2 | API key never logged or displayed | Implemented | masked output in scripts and notifier |
| C3 | Structured logging | Implemented | `app/common/logging_setup.py` |
| C4 | No destructive cleanup | Implemented | `scripts/reset_demo_data.ps1` (demo data only), PID-scoped stop scripts |

## D. TR - Custom application UI/UX independence and presentation quality
*(added late in the project; see section 9 of the delivery note)*

| ID | Requirement | Status | Where / evidence |
|---|---|---|---|
| D1 | Present Savanna Fresh identity, not the framework | Implemented | custom header, sidebar brand, `toolbarMode = "minimal"` |
| D2 | Suppress Deploy button, toolbar, menus, branding, dev controls | Implemented (CSS + config); framework limitation documented below | `app/dashboard/dashboard.py` CSS block |
| D3 | All visible controls are application controls with working actions | Implemented | navigation radio, filters, history slider, auto-refresh toggle, Refresh now |
| D4 | Consistent typography (Segoe UI / Arial / Inter) | Implemented | theme `font` + CSS font stack |
| D5 | Fix `5.06 Â°C` -> `5.06 °C` encoding defect | Implemented | double-encoded source text repaired; UTF-8 enforced; verified in browser (`hasAcirc: false`) |
| D6 | Temperature value and unit stay together | Implemented | non-breaking space between value and `°C` |
| D7 | Light professional theme; green normal / amber warning / red breach | Implemented | `.streamlit/config.toml`, badge styles |
| D8 | Consistent pages: Overview, Storage rooms, Sensors, Temperature history, Event monitoring, Alerts & incidents, Notifications, System health, Settings | Implemented | sidebar navigation |
| D9 | Genuine screenshots of the running application | Implemented | `evidence/` |
| D10 | Record requirement, affected files, limitations | Implemented | this register, `docs/UI_UX_NOTE.md` |

### Framework limitations (documented, not hidden)

Streamlit renders its own page chrome around any app. The project suppresses
what the framework makes suppressible:

- the Deploy button and toolbar (`toolbarMode = "minimal"` + CSS),
- the main menu, footer and status widget (CSS).

Two framework elements are intentionally kept because they are functional,
not branding: the sidebar collapse/expand control (needed to reach filters on
narrow screens) and the browser tab title/icon (set to the application's own
name and snowflake icon). A fully framework-free shell would require replacing
Streamlit with a custom frontend; that would be a much larger change to the
presentation layer only, and the assignment explicitly allows Streamlit, so
it was not done. This is the documented limitation required by the brief.
