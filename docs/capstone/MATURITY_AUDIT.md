# BI Maturity Audit - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-111 (CAT 2 brief item 2; Week 12 checklist "Maturity audit + target architecture")
**Date:** 2026-12-21
**Companion:** `docs/capstone/TARGET_ARCHITECTURE.md`

## 1. Purpose and method

The CAT 2 brief asks for an assessment of Savanna Fresh's **data integration, metric consistency, timeliness, governance and data culture**. This audit scores each dimension from 1 to 5, gives the evidence for the score, and states the target.

Evidence sources: the Assignment 2 system source code, its measured reports (68 tests, latency, recovery), the governance inventory, the analytical warehouse built in Phase P1, and the documentation in this repository. Scores are professional judgements based on that evidence - each one names the artifact it rests on.

**Scale (DAMA-style):**

| Level | Meaning |
|---|---|
| 1 Initial | Ad hoc; undocumented; no repeatable practice |
| 2 Developing | Some practice exists but is inconsistent or partial |
| 3 Defined | Documented, standard practice; repeatable |
| 4 Managed | Measured, tested and monitored with evidence |
| 5 Optimised | Continuously improved; governed with feedback loops |

## 2. Dimension assessments

### 2.1 Data integration - current 3, target 4

| Level | Descriptor |
|---|---|
| 1 | Manual files; no pipeline |
| 3 (current) | One real automated pipeline with schema contracts and idempotent loads |
| 5 | Multi-source, governed, self-service integration |

**Evidence for 3:** Kafka → stream processor → SQLite is a real automated pipeline with an event contract (`app/common/schema.py`), deduplication, replay safety and JSON validation. **Why not 4:** only one source domain (IoT) is integrated; there is no POS, finance, CRM or supplier integration in the operational system, and no analytical integration existed before this phase. **Target 4:** the new analytical warehouse integrates the operational data with the synthetic commercial reference data through a tested ELT layer.

### 2.2 Metric consistency - current 1, target 4

**Evidence for 1:** no semantic layer, no metric dictionary, no owners. Dashboard SQL in `data_access.py` computes metrics directly; the same concept could be computed differently on different pages. The Gross Profit conflict named in the brief is not even representable because no commercial data existed. **Target 4:** a governed YAML metric catalogue compiled to SQL views, a KPI dictionary generated from it, reconciliation tests per certified metric, and explicit dual Gross Profit definitions.

### 2.3 Timeliness - current 4, target 4

**Evidence for 4:** event-time processing with watermarks, a late-event policy, near-real-time dashboard, measured end-to-end p50 724 ms / p95 734 ms, recovery 60/60 with zero duplicates. **Why not 5:** the dashboard polls every five seconds rather than pushing, and there is no SLA monitoring or alert on pipeline lag. Target stays 4 - this is the system's strongest dimension and CAT 2 should not weaken it.

### 2.4 Governance - current 2, target 4

**Evidence for 2:** strong secrets hygiene (no hard-coded keys, key never logged), heartbeat/error/offset logging, and honest delivery statuses. **Missing:** classification, access control, row-level security, masking, lineage, retention, DPA mapping, audit-log analytics, fairness assessment, ethics charter. **Target 4:** the Week 11 control stack implemented in P4, with a mandatory annex.

### 2.5 Data culture - current 1, target 3

**Evidence for 1:** an academic deployment with no users, no training, no champions, no adoption process and no feedback loop. **Target 3:** an ADKAR plan, a pilot/parallel-run design and adoption metrics (a 5 is not realistic for a capstone and is not claimed).

## 3. Summary

| Dimension | Current | Target | Gap |
|---|---:|---:|---:|
| Data integration | 3 | 4 | 1 |
| Metric consistency | 1 | 4 | 3 |
| Timeliness | 4 | 4 | 0 |
| Governance | 2 | 4 | 2 |
| Data culture | 1 | 3 | 2 |
| **Mean** | **2.2** | **3.8** | **1.6** |

## 4. Interpretation

The system is **maturity-unbalanced**: world-class streaming timeliness beside an almost absent metric and governance layer. This is the classic "technology before semantics" profile. CAT 2's value is therefore not in more streaming - it is in turning a working real-time system into a governed BI product with trustworthy metrics, documented controls and a value case.

## 5. Recommendations traceable to CAT 2 work

| Recommendation | CAT 2 task |
|---|---|
| Build the analytical warehouse and star schema | T-101 to T-106 |
| Add data-quality tests and reconciliation | T-107, T-108 |
| Add the commercial reference data and Gross Profit definitions | T-109, T-201 |
| Build the semantic layer and KPI dictionary | T-201 to T-205 |
| Implement the governance control stack and DPA annex | T-401 to T-410 |
| Engineer the KPI framework, ROI and ADKAR | T-501 to T-507 |
| Re-run this audit at the end to show movement | Final report (P6) |

## 6. Limitations

- Scores are single-assessor judgements; the evidence is cited so a reviewer can disagree with a specific score.
- The organisation is simulated: "data culture" is assessed on the project artefacts, not on employees.
- The audit will be re-run at the end of the capstone; this version records the starting point.
