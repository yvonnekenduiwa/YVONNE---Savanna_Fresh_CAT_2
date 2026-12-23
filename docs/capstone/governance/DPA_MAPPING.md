# Kenya DPA (2019) Mapping, Privacy Notice and Breach Runbook

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-405 (CP-05)
**Sources:** Week 11 course notes (Kenya DPA 2019 and 2021 Regulations); Data Protection Act 2019 as summarised there. Legal specifics must be confirmed with the ODPC or a lawyer in a real deployment.

## 1. Personal-data inventory

| Asset | Personal data? | Classification | Where |
|---|---|---|---|
| SMS recipient phone number (`AT_RECIPIENT_PHONE`, `notifications.recipient`) | **Yes** - identifies a person | Personal | `.env`, operational DB, masked everywhere else |
| Audit-log actor | **Yes** - a user identity | Personal | `audit_log.actor` (demo value only) |
| Temperature readings, room metadata, incidents, latency | No | Internal | Operational and analytical DBs |
| Synthetic commercial data | No (not real people) | Confidential | Reference CSVs |
| API key | Not personal - **sensitive** | Sensitive | `.env` only |

Only one class of personal data is processed: a phone number used to deliver operational alerts. All sensor data is simulated.

## 2. Obligation mapping

| Obligation (Week 11 notes) | Applies | Design decision | Evidence | Residual risk |
|---|---|---|---|---|
| Lawful basis and purpose limitation | Yes | Purpose: operational cold-chain alerts only. No reuse for scoring, marketing or profiling. | This document; architecture statement | Low |
| Registration with the ODPC (controller/processor) | Organisation-level | Not performed for an academic demo. Recorded as a **production prerequisite**. | Governance annex §8 | Production gap, documented |
| Data-subject rights: access, correction, deletion, objection | Yes | A deletion procedure removes the number from `notifications`, `audit_log` details and `.env`; caches are rebuilt. | §5 procedure; runbook | Medium |
| Breach notification within 72 hours (2021 Regulations) | Yes | Runbook in §6: detect, contain, assess, notify. | §6 | Medium |
| Cross-border transfer safeguards | Limited | Processing is local. The SMS provider (Africa's Talking) is a third-party processor receiving the phone number; no external LLM or cloud analytics. | Architecture statement | Low |
| Automated decision-making (s.35) with human review | Partly | Alerts are automated notifications, not adverse decisions about people. A human operator decides and acts; no right or benefit is denied automatically. | Human-oversight section; audit log | Low |
| Security safeguards (integrity, confidentiality) | Yes | Read-only analytics access, masked PII, git-ignored secrets, role model. | Tests; `secret_scan.txt` | Low |
| Retention limits | Yes | Demo: 90 days for audit logs; notifications kept for the demo DB; production policy defined in §4. | §4 | Medium |
| Accountability / records of processing | Yes | This mapping is the record. | This document | Low |

**GDPR contrast (for the report):** Kenya DPA penalties - up to KES 5 million or 1% of annual turnover, whichever is lower - versus GDPR's €20M or 4% of global turnover (per the Week 11 notes).

## 3. Lawful-basis statement (draft)

The alert phone number is processed on the basis of the operator's consent/legitimate interest in receiving cold-chain alerts, for the sole purpose of delivering breach notifications. No other personal data is collected. In a real deployment the basis would be documented in an ODPC-compliant privacy notice.

## 4. Retention and deletion procedure

1. Phone number: retained only while the alert integration is active; removed on request or deactivation.
2. Notification rows: kept for the demo period; a production policy would cap them (for example 12 months).
3. Audit log: 90 days in the demo, 12 months recommended in production.
4. Deletion: clear `notifications.recipient`, `audit_log.details`, and the `.env` value; rebuild the analytics warehouse (it is derived and disposable).

A test verifies that masking is applied in every derived table.

## 5. Privacy notice (draft, one paragraph)

"Savanna Fresh's cold-chain monitoring system processes the phone number of the operator who receives temperature alerts, for the purpose of sending those alerts. No other personal data is collected. The number is never displayed in full, is not shared beyond the SMS provider, and is deleted on request. Data is retained for the demo period and then deleted. Contact the project owner to exercise access, correction, deletion or objection rights."

## 6. Breach response runbook (72-hour duty)

| Step | Action | Owner | Time |
|---|---|---|---|
| 1 Detect | Anomaly in audit log, repository secret scan, or notification of leaked `.env`/archive | Data steward | Immediate |
| 2 Contain | Rotate the Africa's Talking API key; revoke access; remove the leaked artifact; stop the affected service | Privacy lead | 0-4 h |
| 3 Assess | What data: phone number(s), key. How many subjects. Likelihood of harm. | Privacy lead | 4-24 h |
| 4 Notify | If a real risk to data subjects: notify ODPC and affected individuals within 72 hours (per the notes' reading of the 2021 Regulations) | Privacy lead | ≤ 72 h |
| 5 Record | Incident record: cause, data, actions, notification decision | Data steward | ≤ 72 h |
| 6 Review | Update controls and the risk register | Ethics reviewer | 1-2 weeks |

**Known exposure (from Report 002 §18.3):** the two project ZIPs in the original Assignment 2 folder contain `.env` (and one contains the credential note). Recommendation: rotate the key before sharing any archive. The original folder is not modified.

## 7. Residual risks and production gaps

1. ODPC registration is not done (production prerequisite).
2. No identity provider - the role model is a demonstration.
3. Deletion is documented and testable but not automated end-to-end.
4. The SMS provider is a third-party processor; a data-processing agreement would be required in production.

## 8. Human oversight of automated alerts

The breach rule creates incidents and sends one SMS per confirmed incident automatically. It does not deny credit, employment or any other right, so s.35's adverse-decision scenario does not apply. The operator remains the decision-maker: the alert is advisory, and acknowledgement/response is planned to be captured (P5, M-06 MTTA).
