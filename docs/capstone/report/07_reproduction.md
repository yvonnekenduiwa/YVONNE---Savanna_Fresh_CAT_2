# Appendix D. Reproduction Guide

All commands run from the project root (`Savanna_Fresh_CAT_2`) on Windows with the project virtual environment.

## Prerequisites

- Python 3.10+ (verified 3.12.10), JDK 17 for the Kafka broker.
- Dependencies: `scripts\setup.ps1` or `scripts\setup_venv_uv.ps1`.
- Observability data: `data\coldchain.db` (the operational database).

## Analytical warehouse

```powershell
.\.venv\Scripts\python.exe -m app.analytics.build              # ELT build + DQ + reconciliation
.\.venv\Scripts\python.exe -m app.analytics.build --full-refresh
.\.venv\Scripts\python.exe -m app.analytics.metrics compile    # semantic views
.\.venv\Scripts\python.exe -m app.analytics.metrics query M-01 --dimensions room_name
.\.venv\Scripts\python.exe -m app.analytics.docsgen            # lineage + catalogue
```

## Business value

```powershell
.\.venv\Scripts\python.exe scripts\generate_reference_data.py  # SYNTHETIC reference data
.\.venv\Scripts\python.exe scripts\roi_model.py
.\.venv\Scripts\python.exe scripts\fairness_assessment.py
```

## Real-time evidence (requires the Kafka broker)

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start_broker.ps1
.\.venv\Scripts\python.exe scripts\latency_test.py
.\.venv\Scripts\python.exe scripts\recovery_test.py
powershell -ExecutionPolicy Bypass -File scripts\stop_broker.ps1
```

## Tests and dashboard

```powershell
.\.venv\Scripts\python.exe -m pytest -m "not integration"
.\.venv\Scripts\python.exe -m streamlit run app\dashboard\dashboard.py
```

## Repository and security checks

```powershell
.\.venv\Scripts\python.exe scripts\secret_scan.py
git log --oneline
```

## Evidence locations

- `evidence\cat2\p0` to `p5` - per-checkpoint test and analysis artifacts.
- `reports\` - latest test XML, latency, recovery, ROI and fairness outputs.
- `docs\analytics\`, `docs\capstone\` - the documents assembled into this report.
