# Requirements Traceability Matrix

Maps each Assignment 2 requirement to where it is implemented, how it is
tested, the evidence, and its status.

Legend: **Implemented** = built and verified in this environment;
**Implemented - delivery unverifiable** = code path and API auth verified, but
real handset delivery cannot be proven from the sandbox.

## A. Assignment (Week 9 Lab 3, Option B)

| # | Requirement | Implementation | Test | Evidence | Status |
|---|---|---|---|---|---|
| A1 | Python producer emits JSON IoT events with event_time, entity ID, temperature | `app/producer/simulator.py`, `run_producer.py` | `tests/test_simulator.py` (validity, determinism, duplicates, disorder, lateness, invalid) | `reports/pytest-results.xml` | Implemented |
| A1b | Deliberate out-of-order and late events | `ColdChainSimulator.tick` hold buffer + late injection | `test_out_of_order_events_are_delivered_later`, `test_late_events_have_old_timestamps` | pytest XML | Implemented |
| A2 | Kafka or Redpanda broker (Kafka-compatible) | `vendor/kafka_2.13-4.4.0`, `config/kafka-server.properties`, `scripts/start_broker.ps1` | Broker connectivity/offset checks in `app/broker/admin.py`; integration runs | `evidence/08_system_health.png`, `reports/recovery_test_report.md` | Implemented (Apache Kafka 4.4 KRaft, native Windows, no Docker) |
| A3 | 5-minute tumbling window processing | `app/processing/windows.py` | `tests/test_windows.py` | pytest XML | Implemented |
| A3b | Watermark-based late handling | `TumblingWindowEngine` (watermark = max event time - 120 s) | `test_late_event_after_close_is_recorded_not_aggregated`, `test_out_of_order_within_lateness_is_included` | pytest XML; `late_events` shown on `evidence/05_event_monitoring.png` | Implemented |
| A4 | Aggregates to Postgres/SQLite | `app/database/schema.sql`, `db.py` | `tests/test_database.py`, `tests/test_pipeline.py` | pytest XML | Implemented (SQLite) |
| A5 | Live dashboard with "data as of" | `app/dashboard/` | `tests/test_dashboard.py` | `evidence/01_dashboard_overview.png` … `09_settings.png` | Implemented (Streamlit) |
| A6 | Breach > 8 °C sustained 5 min → SMS via Africa's Talking sandbox | `app/processing/breach.py`, `app/alerts/notifier.py` | `tests/test_breach.py`, `tests/test_notifier.py`, `test_breach_confirmed_after_five_minutes_and_notified_once` | `evidence/07_notifications.png`, `evidence/10_sms_credential_probe.txt`, `11_sms_simulation.txt` | Implemented - delivery unverifiable |
| A7 | Measure end-to-end latency, report p50/p95 | `scripts/latency_test.py` | Integration run (180 events) | `reports/latency_report.md`, `evidence/13_latency_summary.txt` | Implemented |
| A8 | Kill and restart consumer for offset recovery | `scripts/recovery_test.py` | Integration run | `reports/recovery_test_report.md`, `evidence/12_recovery_summary.txt` | Implemented |
| A9 | Architecture diagram | `docs/ARCHITECTURE.md` | - | document | Implemented |
| A10 | 1-page operations note | `docs/OPERATIONS_NOTE.md` | - | document | Implemented |

## B. Data quality

| # | Requirement | Implementation | Test | Evidence | Status |
|---|---|---|---|---|---|
| B1 | Duplicates not double counted | `raw_events.event_id` PK + `INSERT OR IGNORE`; `duplicate_events` | `test_duplicate_event_id_dropped`, `test_duplicate_event_not_counted_twice` | pytest XML | Implemented |
| B2 | Out-of-order handling | watermark + window buffer | `test_out_of_order_within_lateness_is_included` | pytest XML | Implemented |
| B3 | Record too-late events | `late_events` table, window counter | `test_late_event_recorded_not_restated` | pytest XML | Implemented |
| B4 | Invalid event handling | `app/common/schema.py`; `rejected_events` | `tests/test_schema.py`, `test_invalid_event_rejected` | pytest XML | Implemented |
| B5 | Partition by sensor/room | producer key = `sensor_id` | recovery per-partition offsets | `reports/recovery_test_report.md` | Implemented |
| B6 | Document late-event effect on aggregates | `docs/ARCHITECTURE.md` §6, docstring in `windows.py` | - | document | Implemented |

## C. Security / reliability

| # | Requirement | Implementation | Test | Evidence | Status |
|---|---|---|---|---|---|
| C1 | No hardcoded credentials | `.env` (git-ignored), `.env.example` | `test_no_credential_leak_in_response` | `.gitignore` | Implemented |
| C2 | Key never logged/displayed | masking in notifier, scripts, docs | same | `evidence/10_sms_credential_probe.txt` (key absent) | Implemented |
| C3 | Structured logging | `app/common/logging_setup.py` | - | `logs/*.log` JSON lines | Implemented |
| C4 | No destructive cleanup | `reset_demo_data.ps1` (demo data only), `stop_system.ps1` (tracked PIDs) | manual | scripts | Implemented |

## D. TR - UI/UX independence and presentation quality

| # | Requirement | Implementation | Test | Evidence | Status |
|---|---|---|---|---|---|
| D1 | Savanna Fresh identity | header + sidebar brand in `dashboard.py` | `test_overview_kpis_present` | screenshots | Implemented |
| D2 | Suppress framework chrome | `toolbarMode=minimal` + CSS | live DOM check | screenshots show no Deploy/menu/footer | Implemented (documented limitation) |
| D3 | All controls functional | nav radio, filters, slider, toggle, refresh | manual browser use | screenshots | Implemented |
| D4 | Consistent typography | theme font + CSS stack | visual review | screenshots | Implemented |
| D5 | `Â°C` → `°C` | `scripts/repair_encoding.py` | browser DOM check (no `Â`) | screenshots | Implemented |
| D6 | Value and unit together | non-breaking space | visual review | screenshots | Implemented |
| D7 | Light theme + status colours | `.streamlit/config.toml`, badge CSS | visual review | screenshots | Implemented |
| D8 | Consistent multi-page product | 9 pages | `test_navigation_has_all_pages` | screenshots | Implemented |
| D9 | Genuine screenshots | browser capture | - | `evidence/01`…`09` | Implemented |
| D10 | Requirement recorded | `docs/REQUIREMENTS_REGISTER.md`, `docs/UI_UX_NOTE.md` | - | documents | Implemented |
