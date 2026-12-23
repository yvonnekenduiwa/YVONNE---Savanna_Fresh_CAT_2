# Data Classification Register

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-401 (CP-05)
**Taxonomy:** Week 11 course notes - Public / Internal / Confidential / Personal / Sensitive.

## 1. Rules per class

| Class | Rule |
|---|---|
| Public | May be released. Nothing in this project is public by default. |
| Internal | Authenticated use only; may appear in the academic report. |
| Confidential | Aggregated before display; never published as raw records. |
| Personal | Masked in every interface and log; retention limited; DPA applies. |
| Sensitive | Never displayed or logged; git-ignored; rotate if exposed. |

## 2. Asset and field register

| Asset / field | Class | Notes |
|---|---|---|
| `.env` `AT_API_KEY` | **Sensitive** | Git-ignored; masked in output; never logged |
| `Africa's _Talking-Sandbox._api_details.txt` | **Sensitive** | Credential note; git-ignored |
| `notifications.recipient` | **Personal** | Phone number; masked in analytics, data access and UI |
| `audit_log.actor` | **Personal** | Demo identity only |
| `branches`, `storage_rooms`, `sensors` | Internal | Operational reference data |
| `raw_events` (temperature, humidity, room) | Internal | No personal identifiers |
| `window_aggregates`, `incidents`, `late_events`, `duplicate_events` | Internal | Operational history |
| `rejected_events.raw_payload` | Internal | Could contain arbitrary payload - review before sharing |
| `notifications.message` | Internal | Contains room/branch context, no name |
| `latency_measurements`, `consumer_offsets_log`, `service_heartbeats`, `processing_errors`, `dashboard_refreshes` | Internal | Observability |
| `data/analytics.db` (derived) | Internal / Personal | Contains masked recipient only |
| `data/*.db` backups and `-wal`/`-shm` files | **Confidential** | May contain the unmasked number - never share |
| `data/reference/*.csv` | **Confidential** | SYNTHETIC commercial values, labelled |
| ROI model, business case, cost figures | Confidential | Internal decision material |
| `metrics/metrics.yml`, `docs/analytics/*` | Internal | Definitions are shareable in the report |
| Governance documents (charter, DPA mapping) | Internal | Shareable in the academic submission |
| Capstone report and presentation | Internal | Becomes the submitted academic package |
| Kafka logs, runtime logs | Internal | May contain operational detail; git-ignored |
| `.venv`, `vendor/` | n/a | Third-party software, not data |

## 3. Handling summary

- **Never commit** Sensitive or Personal data. The `.gitignore` excludes `.env`, the credential note and all databases.
- **Never display** a full phone number - only masked forms.
- **Aggregate or suppress** Confidential figures when shown in dashboards (n < 5 suppression applies to grouped displays).
- **Label** synthetic data everywhere.

## 4. Verification

The secret scan (`scripts/secret_scan.py`) checks every Git-tracked file for the API key value and common credential patterns. The masking tests check the notification path. The classification is reviewed whenever a new data asset is added.
