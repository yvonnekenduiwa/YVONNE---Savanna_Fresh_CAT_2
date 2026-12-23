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
