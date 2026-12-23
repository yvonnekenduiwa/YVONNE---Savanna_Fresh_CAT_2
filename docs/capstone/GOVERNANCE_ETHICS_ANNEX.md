# Governance and Ethics Annex - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-410 (assembled from T-401 to T-409)
**Requirement source:** Week 11 course notes - the governance audit is a mandatory capstone annex.

## 1. Purpose and scope

This annex documents the governance, privacy, fairness and accountability controls for the Savanna Fresh cold-chain BI system: the operational stream, the analytical warehouse, the semantic layer and the dashboards. It states honestly which controls are **implemented**, which are **demonstrated in a limited academic form**, and which are **proposed production controls** that do not exist here.

## 2. Requirement coverage

| Requirement | Where addressed |
|---|---|
| D-01 Control stack | §3, §5, §6, §7, §8 |
| D-02 Kenya DPA | §9 + `governance/DPA_MAPPING.md` |
| D-03 Privacy techniques | §10 |
| D-04 Bias/fairness | §11 + `governance/FAIRNESS_ASSESSMENT.md` |
| D-05 Ethics Charter | §12 + `governance/DATA_ETHICS_CHARTER.md` |
| D-06 Ownership and audit frequency | §13 |
| D-07 Remediation roadmap | §14 |
| D-08 Annex in the capstone | This document |

## 3. Governance control stack - implemented vs proposed

| Layer | Control | Status | Evidence |
|---|---|---|---|
| Classification | Field-level register (Public/Internal/Confidential/Personal/Sensitive) | **Implemented** | `governance/DATA_CLASSIFICATION.md` |
| Access | Role model with least-privilege metric access | **Implemented (demo)** | `app/analytics/governance.py`; `tests/test_governance.py` |
| Access | Row-level branch scope | **Implemented (demo)** | same |
| Access | Column masking of phone numbers | **Implemented** | `stg_notifications`, `data_access.notifications`, tests |
| Access | Authentication / SSO / per-user identity | **Proposed** - not in the academic prototype | Documented limitation |
| Quality | Declarative DQ suite + reconciliation | **Implemented** | `app/analytics/dq.py`; `dq_test_results` |
| Lineage | Model lineage + data catalogue | **Implemented** | `docs/analytics/LINEAGE.md`, `DATA_CATALOGUE.md` |
| Audit | Audit log of access and denials | **Implemented (basic)** | `audit_log`; `recent_audit`, `audit_summary` |
| Audit analytics | Review of the audit log itself | **Implemented (basic)**, monthly review defined | §8 |

## 4. What the controls actually do

- **Access:** an executive viewer can see commercial KPIs but not raw events; an operations analyst can see operational and raw data but not commercial data, and is restricted to a selected branch; a steward/administrator sees all analytical data. Phone numbers are masked for every role.
- **Masking:** applied at the Silver model and at the dashboard data-access layer, so the full number never reaches the UI.
- **Suppression:** `suppress_small_cells` replaces grouped values when the count is under 5. It is unit-tested with a small-cell fixture; on the demo data no group falls below the threshold, so it does not visibly trigger (honest statement).
- **Audit:** every KPI page view records role, visible/denied metric counts; denied access is recorded with outcome DENIED. Details never contain secrets or full phone numbers.

## 5. Access control and least privilege

| Role | Commercial metrics | Raw operational events | Branch scoped | PII |
|---|---|---|---|---|
| Executive viewer | Yes | No | No | Masked |
| Operations analyst | No | Yes | Yes | Masked |
| Data steward | Yes | Yes | No | Masked |
| Administrator | Yes | Yes | No | Masked |

**Limitation:** the role is selected in the demo UI; a real deployment needs an identity provider and per-user accounts. This is the minimum demonstrable model required by DEC-09, not production authentication.

## 6. Data quality

38 declarative rules and 23 reconciliation checks run on every build (Freshness, uniqueness, referential integrity, SCD2 integrity, range and row-count checks). A CRITICAL failure fails the build. Details: `docs/analytics/DATA_MODEL.md`, `evidence/cat2/p1/analytics_build_summary.json`.

## 7. Lineage and metadata

Lineage is generated from the model graph (38 models) into `lineage.json` and `LINEAGE.md`; the data catalogue lists every table and column. A metric without lineage cannot be certified.

## 8. Audit logging and review

- Events: KPI page views, metric access denials, (future) alert acknowledgements, build runs.
- Table: `audit_log(ts, actor, role, action, object, outcome, details)`.
- Retention: 90 days (demo); 12 months recommended in production.
- Analytics: `audit_summary()` shows events per role/action/outcome. **Review cadence: monthly**, checking failed/denied access and unusual volumes.

## 9. Kenya Data Protection Act 2019

Full mapping, privacy notice draft, retention/deletion procedure and the 72-hour breach runbook: `governance/DPA_MAPPING.md`. Summary: the only personal data is an SMS phone number; it is masked, purpose-limited and deletable. ODPC registration and a processor agreement are production prerequisites, not academic ones.

## 10. Privacy-preserving ladder

| Rung | Technique | Applied? | Evidence / reason |
|---|---|---|---|
| Minimise | Only the phone number is personal | **Yes** | Data inventory |
| Mask | Phone masked in every layer | **Yes** | Tests |
| Aggregate | Metrics at room/day grain | **Yes** | Metric catalogue |
| Suppress | n < 5 cells suppressed | **Yes** (tested; not triggered on demo data) | Unit test |
| Noise / differential privacy | Not applied | **No** - documented reason: operational alerts must stay precise and the data is not published; suppression covers the release risk | This annex |
| k-anonymity check | Conceptual check only | **Partly** - a single-recipient set cannot be released | This annex |
| Synthetic data | All sensor and commercial data is simulated | **Yes** | Labels |

## 11. Bias and fairness

Full assessment: `governance/FAIRNESS_ASSESSMENT.md`. Headline: alerts are a burden, so the benefit-direction four-fifths analogue (0.00 by room when the zero-alert room is included; 0.44 by branch) is not the right screen. The meaningful index is the **burden ratio**: **1.37 by room** - Dairy & Eggs Room is the only group above 1.25× the median - and **1.09 by branch** with no group flagged. The likely driver is the single global 8°C threshold against different room target ranges, not intentional discrimination. A per-room threshold is a possible remediation but is a business-rule change requiring approval (DEC-01).

## 12. Data Ethics Charter

`governance/DATA_ETHICS_CHARTER.md` - 9 articles, named owners and an annual review date (2027-12-21).

## 13. Ownership and audit calendar

| Role | Owner |
|---|---|
| Data & BI Owner (accountable) | Yvonne |
| Data Steward | Yvonne |
| Privacy & Security Lead | Yvonne (lecturer oversight) |
| Ethics Reviewer | Lecturer / peer |
| Independent Verifier | Peer review / re-run |

| Activity | Frequency |
|---|---|
| DQ and reconciliation | Every build |
| Access review | Monthly |
| Audit-log review | Monthly |
| Fairness re-assessment | Per release, at least quarterly |
| Governance audit | Quarterly |
| Charter review | Annually (next 2027-12-21) |
| Incident review | As needed, within 72 h |

## 14. Remediation roadmap (consolidated)

| ID | Action | Risk | Effort | Priority | Owner | Status |
|---|---|---|---|---|---|---|
| REM-01 | Rotate the SMS key and strip `.env` from archives before sharing | High | S | P1 | Yvonne | **OPEN - owner action** |
| REM-02 | Production authentication (SSO, per-user identity) | Medium | L | P3 | Yvonne | Proposed |
| REM-03 | Per-room alert thresholds if approved (DEC-01) | Medium | M | P2 | Yvonne | Awaiting decision |
| REM-04 | ODPC registration and SMS-processor agreement | Medium | S | Production | Yvonne | Out of academic scope |
| REM-05 | Automate deletion across derived tables | Medium | M | P2 | Yvonne | Partly done (rebuild) |
| REM-06 | Monthly audit-log review discipline | Low | S | P1 | Yvonne | Defined, not yet exercised |
| REM-07 | Demonstrate suppression with a triggering fixture in the UI | Low | S | P3 | Yvonne | Tested only |
| REM-08 | Model card if a predictive model is approved | Low | M | P3 | Yvonne | Conditional (DEC-04) |

## 15. Honest limitations

1. No production authentication or identity management.
2. ODPC registration and legal review are production tasks, not done.
3. Fairness analysis is on simulated non-human groups.
4. Suppression is tested but does not trigger on the demo data.
5. Audit-log entries use a demo actor identity.
6. The ethics reviewer role is not yet filled by a real person.

## 16. Acceptance checklist

| Criterion | Result |
|---|---|
| Every Week 11 control-stack layer addressed | **Yes** (§3) |
| At least one working control per layer, or an explanation | **Yes** |
| DPA obligations mapped with residual risks | **Yes** |
| Privacy ladder addressed rung by rung | **Yes** (§10) |
| Fairness measured, not asserted | **Yes** (§11) |
| Charter with owners and review dates | **Yes** |
| Remediation roadmap prioritised | **Yes** (§14) |
| Implemented vs proposed clearly distinguished | **Yes** |
| No secret or personal data in this annex | **Yes** |
