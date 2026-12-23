# Savanna Fresh Cold-Chain Intelligence

## An End-to-End BI Transformation with Real-Time Analytics, a Governed Semantic Layer and a Defensible Business Case

**Course:** Advanced Business Intelligence (BIT 2401) - JKUAT
**Student:** Kenduiwa Cheruto Yvonne
**Registration:** SCT221-D1-0064/2023
**Date:** 2026-12-21
**Version:** 1.0
**Project:** `Savanna_Fresh_CAT_2`

<div class="pagebreak"></div>


# Contents

- Executive Summary
- 1. Introduction and Business Context
- 2. BI Maturity Audit - Savanna Fresh CAT 2
- 3. Target BI Architecture - Savanna Fresh CAT 2
- 4. Analytical Data Model - Savanna Fresh CAT 2
- 5. Metric Catalogue and Semantic Layer Design
- 6. Advanced BI Element - Scope and Evidence
- 7. Governance and Ethics Annex - Savanna Fresh CAT 2
- 8. Kenya DPA (2019) Mapping, Privacy Notice and Breach Runbook
- 9. Fairness and Bias Assessment
- 10. Corporate Data Ethics Charter - Savanna Fresh Cold-Chain BI
- 11. Business Value Framework - North Star, Balanced Scorecard and OKRs
- 12. Business Case - Cost Model, ROI and Sensitivity
- 13. ADKAR Change Management and Stakeholder Plan
- 14. Results, Testing and Evidence
- 15. Limitations and Future Work
- 16. Conclusion
- 17. References
- Appendix A. KPI Dictionary - Savanna Fresh CAT 2
- Appendix B. Requirements Traceability
- Appendix C. CAT 2 Evidence Register
- Appendix D. Reproduction Guide

# Executive Summary

Savanna Fresh Foods is a Kenyan agri-retail chain whose data is split across a POS system, an e-commerce database and fragmented supplier records. Its executive team cannot see inventory against sales in real time, its Sales and Finance teams compute "Gross Profit" differently, and cold-room problems are detected too late to protect perishable stock. This capstone addresses those three problems with a working Business Intelligence system, not a slide deck.

**What exists and works.** Starting from the verified real-time cold-chain monitoring system (Kafka ingestion, event-time windowing, sustained-breach detection, SMS alerting and a nine-page operational dashboard), the project adds:

- an **analytical warehouse** with Bronze, Silver and Gold layers (38 SQL models), including a star schema with SCD2 dimensions, point-in-time fact joins and a supplier dimension - the dimension the course's Assignment 1 brief explicitly requires;
- a **governed semantic layer** with a machine-readable metric catalogue, compiled SQL views, a validated query API and a generated KPI dictionary. Gross Profit is defined twice - Commercial (Revenue − COGS) and Finance (Revenue − COGS − Logistics − Spoilage) - with a tested bridge between them;
- a **governance and ethics annex** with working controls: role-based access, branch row-level scope, phone masking, small-cell suppression, audit logging, a Kenya DPA mapping, a fairness assessment and a Data Ethics Charter;
- a **business-value package**: North Star selection, balanced scorecard, OKRs, a reproducible ROI model with one-way sensitivity and Monte Carlo analysis, and an ADKAR change plan.

**Headline verified results** (all reproducible from the repository):

| Measure | Result |
|---|---|
| Automated tests | 116 passed, 0 failed |
| Data-quality rules | 41 of 41 passed |
| Reconciliation checks | 23 passed, 0 failed, 1 advisory warning |
| End-to-end latency (fresh run) | p50 1,448 ms, p95 1,487 ms (n = 180) |
| Consumer recovery | 60 of 60 events, lag 30 → 0, 0 duplicates, replay 60 |
| Certified metrics | 16 of 19 defined (3 planned with reasons) |
| North Star (Safe Stock-Hours %) | 82.2% |
| Operational database modified by analytics | No - SHA-256 unchanged |

**What is not proven.** The data is simulated, the commercial figures are synthetic, and the ROI base case is honestly **negative** (NPV −KES 204,276) at the synthetic spoilage baseline; it breaks even at a 1.61% baseline and becomes positive with labour savings. The capstone therefore recommends measuring the real baseline before a commercial commitment. Power BI and predictive analytics are deferred pending lecturer confirmation and are not required for the mandatory advanced element, which the verified real-time capability already satisfies.

**Deliverables.** A working system, the analytical warehouse, the semantic layer, the governance annex, the business case, the change plan, the automated test suite and this consolidated report.


# 1. Introduction and Business Context

## 1.1 The organisation

Savanna Fresh Foods Ltd is a Kenyan agri-retail chain. The course scenario describes 50 physical branches, a mobile e-commerce app and a network of over 200 local farmers, with data spread across an on-premise POS SQL Server, a cloud PostgreSQL e-commerce database and fragmented Excel/CRM supplier records.

## 1.2 The business problems

1. **Disconnected data** - inventory, sales, cold-chain and supplier data live in different systems.
2. **Inconsistent Gross Profit** - Sales define it as Revenue − COGS; Finance as Revenue − COGS − Logistics − Spoilage. The disagreement has destroyed trust in dashboards.
3. **Delayed spoilage detection** - cold-room temperature problems are found after stock is lost.

## 1.3 Objectives

- Design a modern BI target architecture that builds on the existing system.
- Deliver ELT models, a star schema and a governed semantic layer.
- Demonstrate at least one advanced BI capability (real-time).
- Deliver the mandatory governance and ethics annex.
- Quantify business value with a defensible ROI model and a change-management plan.

## 1.4 Existing foundation

The starting point is a working Assignment 2 system: a Python IoT simulator producing temperature events into Apache Kafka 4.4, an event-time stream processor with watermarks and a sustained-breach state machine, a SQLite operational database (15 tables), an SMS notifier and a nine-page Streamlit dashboard. It was verified during Stage 002: 68 tests passed, all nine pages rendered at mobile and desktop widths, Kafka processed 375 events end to end, and the operational database was unchanged.

## 1.5 Approach

The capstone extends rather than rebuilds that system. The operational path is preserved; an analytical plane (Bronze/Silver/Gold), a semantic layer, governance controls and a business-value model are added beside it. The operational database is read only through a consistent snapshot, and the analytical warehouse is disposable and rebuildable.

## 1.6 Scope

**In scope:** cold-chain operational data, analytical modelling, semantic metrics, governance and ethics, KPI and ROI design, change management and documentation.

**Out of scope (justified):** physical sensors, a production cloud platform, Power BI (deferred, DEC-02), predictive analytics (deferred, DEC-04), production identity management, and any real Savanna Fresh commercial data (none exists).

## 1.7 Honest constraints

- All sensor and commercial data is simulated or synthetic and is labelled as such everywhere.
- The CAT 2 brief available in the workspace is a two-page summary; the lecturer's original brief, deadline and rubric are unknown and recorded as open questions.
- The prototype paragraph in that summary describes a different, simpler prototype (it says the broker and phone notifications were not implemented, which is false for this system), so it is treated as illustrative, subject to lecturer confirmation.


# 2. BI Maturity Audit - Savanna Fresh CAT 2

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


# 3. Target BI Architecture - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-112 (CAT 2 brief item 3; Week 12 checklist "Maturity audit + target architecture")
**Date:** 2026-12-21
**Companion:** `docs/capstone/MATURITY_AUDIT.md`, `docs/analytics/DATA_MODEL.md`

## 1. Design principles

1. **Extend, do not rebuild.** The verified streaming path remains the production path.
2. **Separate operational and analytical stores.** `coldchain.db` is read-only; `analytics.db` is rebuildable.
3. **Evidence over appearance.** Every layer must answer a question the previous layer could not.
4. **No new technology without justification.** The stack is Python, SQLite, pandas, Streamlit, Plotly and PyYAML.
5. **Governance by design.** Classification, masking, lineage and quality apply to every layer.
6. **Metrics are defined once.** Dashboards consume the semantic layer; they do not define metrics.

## 2. As-is (verified Assignment 2 system)

```
IoT simulator -> Kafka -> stream processor -> SQLite (operational) -> Streamlit (9 pages)
                                                  \-> SMS notifier
```

Strengths: real-time, event-time correctness, replay safety, tested. Weaknesses: no analytical models, no semantic layer, no governance, no business metrics.

## 3. To-be architecture

```mermaid
flowchart LR
    subgraph Sources
        IOT[IoT sensor events<br/>simulated]
        FLEET[Fleet registry]
        REF[Commercial reference data<br/>SYNTHETIC]
        LOGS[Operational logs<br/>late / duplicate / rejected / latency]
    end

    subgraph Ingestion
        KAFKA[Apache Kafka 4.4<br/>3 topics]
        PROC[Stream processor<br/>validate / dedupe / windows / breach]
        OPS[(coldchain.db<br/>operational, read-only for analytics)]
    end

    subgraph Analytics["Analytics plane (analytics.db)"]
        BRZ[Bronze<br/>brz_*]
        SLV[Silver<br/>stg_*]
        GLD[Gold<br/>dim / fact / mart]
        SEM[Semantic layer<br/>metric catalogue]
    end

    subgraph Serving
        DASH[Streamlit console<br/>operational + business KPI]
        PBI[Power BI<br/>CONDITIONAL - DEC-02]
        SMS[SMS alerts]
    end

    subgraph Governance["Cross-cutting governance"]
        CLS[Classification]
        RBAC[RBAC / RLS / masking]
        LIN[Lineage and catalogue]
        DQ[Data-quality tests]
        AUD[Audit log]
        DPA[Kenya DPA mapping and charter]
    end

    IOT --> KAFKA --> PROC --> OPS
    PROC --> SMS
    FLEET --> KAFKA
    OPS --> BRZ
    REF --> BRZ
    LOGS --> BRZ
    BRZ --> SLV --> GLD --> SEM
    SEM --> DASH
    GLD --> PBI
    OPS --> DASH
    Analytics --> Governance
```

![Target architecture: sources, ingestion, analytical plane, serving and governance](docs/figures/cat2_architecture.png)

### Layer responsibilities

| Layer | Responsibility | Technology | Status |
|---|---|---|---|
| Ingestion | Real-time events, validation, windows, breach detection | Kafka 4.4, Python | Existing (verified) |
| Operational store | System of record for events, incidents, alerts | SQLite WAL | Existing (verified) |
| Bronze | Immutable copies from a read-only snapshot | SQLite tables | Implemented (P1) |
| Silver | Conformed, typed, business-keyed, masked | SQL models | Implemented (P1) |
| Gold | Star schema + business marts | SQL models | Implemented (P1) |
| Semantic | Governed metric definitions | YAML + compiler + API | Implemented (P2 - 16 certified metrics, 3 planned) |
| Serving | Operational console + analytical reporting | Streamlit; Power BI conditional | Streamlit existing; Power BI conditional |
| Governance | Controls across layers | Policy + code + documentation | Implemented (P4 - controls plus documented production gaps) |

## 4. How the target builds on the existing system

| Existing asset | Reused as |
|---|---|
| Kafka topics and producer/consumer | The only ingestion path - unchanged |
| Stream processor and breach detector | Source of incidents, alerts and window aggregates |
| 15-table SQLite schema | Bronze source, untouched |
| Nine-page Streamlit console | Operational front end - unchanged |
| 68-test suite | Regression baseline (now 90 tests) |
| Architecture and operations documentation | Extended, not rewritten |

No existing component is replaced. The analytics plane is additive.

## 5. Technology decisions and justification

| Choice | Decision | Justification | Risk |
|---|---|---|---|
| Analytical store | SQLite `analytics.db` | Already installed; adequate at demo scale; fully rebuildable | Single-writer; not a production warehouse (documented) |
| Transform runner | In-project Python CLI | DEC-05; works offline; no second stack | Less ecosystem than dbt (documented) |
| Semantic layer | YAML catalogue + compiler | Course concept of decoupled metrics without a server | Custom code to test |
| BI tool | Streamlit primary | Verified, working, mobile-tested | Power BI requirement unresolved (DEC-02) |
| Reference data | Synthetic CSVs | No real Savanna Fresh commercial data exists | Must always be labelled (done) |

Cost considerations: every component is open source and runs locally, so the marginal infrastructure cost is zero; the only potential licence is Power BI Pro if DEC-02 requires it. The TCO model in P5 will quantify this.

## 6. Deployment view

- Single Windows workstation; no cloud dependency.
- Operational services and analytics build run independently (the analytics build takes a snapshot and never locks the dashboard).
- The analytics warehouse is disposable: delete and rebuild from the operational database and the reference CSVs.

## 7. Recommendation

Adopt this architecture. It satisfies the CAT 2 architecture requirement (Bronze/Silver/Gold, integration, semantic layer, BI serving) while preserving the verified real-time system, and it introduces no unjustified technology.


# 4. Analytical Data Model - Savanna Fresh CAT 2

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Status:** implemented (Phase P1, Task T-101)
**Companion documents:** `docs/capstone/TARGET_ARCHITECTURE.md`, `docs/analytics/LINEAGE.md`, `docs/analytics/DATA_CATALOGUE.md`

## 1. Purpose

This document defines the analytical warehouse built beside the existing cold-chain monitoring system: the layers, the models, the grain of every table, the key strategy, the SCD2 design and the documented approximations. It is the design the ELT runner (`app/analytics/`) implements.

## 2. Layered design

| Layer | Prefix | Purpose | Materialisation |
|---|---|---|---|
| Bronze | `brz_` | Faithful copies of the operational tables from a read-only snapshot | Full rebuild |
| Silver | `stg_` | Conformed, typed, deduplicated, business-keyed data (plus synthetic commercial data) | Upsert or rebuild |
| Gold | `dim_`, `fact_`, `mart_` | Star schema and business marts | SCD2, upsert or rebuild |

The operational database `data/coldchain.db` is read-only; the warehouse is a separate `data/analytics.db`. Extraction, snapshotting and idempotency are defined in Report 003 v1.1 sections 8.11-8.12.

## 3. Model inventory

38 models: 13 Bronze, 9 Silver, 16 Gold.

### Bronze (13) - full rebuild

| Model | Source table |
|---|---|
| brz_raw_events | raw_events |
| brz_window_aggregates | window_aggregates |
| brz_incidents | incidents |
| brz_notifications | notifications |
| brz_latency_measurements | latency_measurements |
| brz_rejected_events | rejected_events |
| brz_duplicate_events | duplicate_events |
| brz_late_events | late_events |
| brz_alert_acknowledgements | alert_acknowledgements |
| brz_branches | branches |
| brz_storage_rooms | storage_rooms |
| brz_sensors | sensors |
| brz_consumer_offsets | consumer_offsets_log |

### Silver (9)

| Model | Materialisation | Natural key | Notes |
|---|---|---|---|
| stg_events | upsert | event_id | Room/branch context, `is_late` flag, event date |
| stg_windows | upsert | window_id | Window aggregates with room and branch |
| stg_incident_states | upsert | incident_id | Derived duration and state flags |
| stg_notifications | upsert | notification_id | Recipient **masked** (governance control) |
| stg_latency | upsert | event_id | Pipeline and end-to-end latency |
| stg_acknowledgements | upsert | incident_id | Operator acknowledgement (MTTA source) |
| stg_suppliers | rebuild | - | Supplier versions, oldest first (SYNTHETIC) |
| stg_products | upsert | product_id | Product master (SYNTHETIC) |
| stg_commercial_sales | upsert | sale_date, branch_id, product_id | Both Gross Profit definitions (SYNTHETIC) |

### Gold (16)

| Model | Materialisation | Key / grain | Notes |
|---|---|---|---|
| dim_date | rebuild | date_key (YYYYMMDD) | Static calendar 2024-01-01 to 2027-12-31 (1,461 rows) |
| dim_branch | upsert | branch_id | Surrogate `branch_key` by row_number |
| dim_storage_room | **SCD2** | storage_room_id | Tracked: branch, name, target range, capacity |
| dim_sensor | **SCD2** | sensor_id | Tracked: room assignment, sensor type |
| dim_supplier | **SCD2** | supplier_id | Tracked: name, county, certification; `effective_from` = source `valid_from` |
| dim_product | upsert | product_id | Surrogate `product_key` |
| dim_rule | rebuild | rule_key | Alert rule versions recorded per build |
| fact_temperature_event | upsert | event_id | Event grain; point-in-time room/sensor keys |
| fact_window_aggregate | upsert | window_id | Sensor-window grain |
| fact_incident | upsert | incident_id | Incident grain |
| fact_notification | upsert | notification_id | Attempt grain |
| fact_latency | upsert | event_id | Event grain |
| fact_commercial_sales | upsert | sale_date, branch_id, product_id | Daily sales grain (SYNTHETIC) |
| mart_room_health_daily | rebuild | date_key, storage_room_key | Time-weighted compliance |
| mart_alert_performance | rebuild | day | Incidents and alert attempts |
| mart_excursion_exposure | rebuild | date_key, storage_room_key | Degree-minutes outside range |

## 4. Star schema

```mermaid
graph LR
    dim_branch --> dim_storage_room
    dim_storage_room --> fact_temperature_event
    dim_sensor --> fact_temperature_event
    dim_date --> fact_temperature_event
    dim_rule --> fact_window_aggregate
    dim_supplier --> dim_product
    dim_product --> fact_commercial_sales
    dim_supplier --> fact_commercial_sales
    dim_branch --> fact_commercial_sales
    dim_date --> fact_commercial_sales
    fact_temperature_event --> mart_room_health_daily
    fact_temperature_event --> mart_excursion_exposure
    fact_incident --> mart_alert_performance
    fact_notification --> mart_alert_performance
```

![Star schema: the temperature and commercial constellations](docs/figures/cat2_star_schema.png)

## 5. Dimension design

| Dimension | Surrogate key | SCD2 tracked attributes | Source |
|---|---|---|---|
| dim_date | date_key | - | Generated |
| dim_branch | branch_key | - | branches |
| dim_storage_room | storage_room_key | branch_id, room_name, target_min_c, target_max_c, capacity_litres | storage_rooms |
| dim_sensor | sensor_key | storage_room_id, sensor_type | sensors |
| dim_supplier | supplier_key | supplier_name, county, certification | ref_suppliers |
| dim_product | product_key | - | ref_products |
| dim_rule | rule_key | - | cfg_business_rules |

## 6. SCD2 design

Implemented by `app/analytics/scd2.py`:

- Each source row carries the natural key and one version of the tracked attributes.
- The tracked-attribute hash is compared with the current row.
- Unchanged: nothing happens (idempotent).
- Changed: the current row is closed (`valid_to`, `is_current = 0`) and a new version is inserted.
- The first version is **open-ended in the past** (`1900-01-01`) so that historical facts can join it; later versions start at the change time.
- Historical source versions already superseded are skipped, so a rebuild never resurrects old versions.
- `dim_supplier` sources `valid_from` from the synthetic supplier file, so its two recorded versions (SUP-03 basic → organic certified) load as real history.

Facts join dimensions **point-in-time** (`event_time` between `valid_from` and `valid_to`), not merely to the current row.

## 7. Fact grains and measures

| Fact | Grain | Measures |
|---|---|---|
| fact_temperature_event | one row per accepted event | temperature, humidity, in-target-range flag, late flag |
| fact_window_aggregate | sensor × window | avg/min/max temperature, readings, late events |
| fact_incident | incident | status, peak, breach seconds, duration |
| fact_notification | notification attempt | status, delivered flag |
| fact_latency | event | pipeline and end-to-end latency |
| fact_commercial_sales | date × branch × product | units, revenue, COGS, logistics, spoilage, two Gross Profit values |

## 8. Gross Profit resolution

The CAT 2 brief names "inconsistent Gross Profit calculations" as a business problem. Two formally defined, distinctly named metrics exist:

- **Gross Profit - Commercial** = Revenue − COGS (the Sales definition).
- **Gross Profit - Finance** = Revenue − COGS − Logistics − Spoilage (the Finance definition).

The difference between them is exactly the logistics plus spoilage lines, so the reconciliation is visible rather than argued about. A future semantic-layer metric will expose both and the bridge between them.

## 9. Documented approximations

1. **Time-weighted minutes:** each reading is weighted by the gap to the next reading per sensor, capped at 15 minutes (last reading 5 minutes). This approximates continuous exposure from discrete samples.
2. **Surrogate keys:** non-SCD dimensions use `ROW_NUMBER()` over the natural key. Deterministic for a given snapshot; adding or removing members can renumber keys, so a full refresh is required after membership changes.
3. **Fact keys:** facts use natural business keys as their primary key (stable under replay) while dimensions use integer surrogates.
4. **Logistics allocation:** monthly branch logistics cost ÷ 30 per day - an explicit assumption, not an actual daily figure.
5. **Alert precision** is an approximation: confirmed incidents ÷ alert attempts on the same day. MTTA needs acknowledgement capture (planned for P5).
6. **Freshness** is checked as warehouse parity with the Bronze source, not wall-clock age, because the demo dataset is historical.

## 10. Synthetic reference data

`data/reference/*.csv`, generated by `scripts/generate_reference_data.py` (seed 42) and labelled SYNTHETIC in every file and in `ref_provenance`:

| File | Content |
|---|---|
| suppliers.csv | 6 suppliers; SUP-03 has two versions for SCD2 |
| products.csv | 12 products mapped to suppliers |
| daily_sales.csv | 60 days × 3 branches × 12 products |
| logistics_costs.csv | Monthly cost per branch |
| spoilage_records.csv | 40 spoilage events |

These are not Savanna Fresh actuals and must never be presented as measured business results.


# 5. Metric Catalogue and Semantic Layer Design

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-201 (design), T-202 to T-205 (implementation, tests, dictionary)
**Status:** implemented (Phase P2 / CP-03)
**Companion documents:** `docs/capstone/KPI_DICTIONARY.md` (generated), `docs/analytics/DATA_MODEL.md`

## 1. Purpose

The semantic layer is the single source of truth for business metrics. Dashboard pages and BI tools consume metric definitions; they do not define metrics themselves. This resolves the "metric fragmentation" problem the course describes (Week 2) and the Gross Profit inconsistency named in the CAT 2 brief.

## 2. Where the definitions live

- **Source of truth:** `metrics/metrics.yml` (versioned in Git, one owner per metric).
- **Compiler and API:** `app/analytics/metrics.py`.
- **Compiled views:** `metric_<id>` in `data/analytics.db`, one per implemented metric.
- **Business-facing dictionary:** `docs/capstone/KPI_DICTIONARY.md`, generated from the YAML - never edited by hand.

## 3. Definition schema

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Stable identifier (M-nn), never reused |
| `name` | yes | Business name |
| `description` | yes | Plain-language definition, including caveats |
| `owner` | yes | Accountable business role |
| `type` | yes | additive / ratio / average / gauge |
| `status` | yes | implemented / planned |
| `certification` | yes | certified (reconciled by tests) / draft |
| `formula` | implemented only | SQL aggregate expression over the source model |
| `source_model` | yes | Gold mart or fact the metric is computed from |
| `grain` | yes | Unit of one source row |
| `dimensions` | yes | Allowed grouping columns (a query may use any subset) |
| `filters` | no | Static WHERE clauses that are part of the definition |
| `target`, `unit`, `version` | no | Display and governance metadata |
| `deferral_reason` | planned only | Why the metric is not computable yet |

## 4. Design rules

1. **Ratios are re-aggregated from source rows**, never averaged from an already-aggregated ratio. Querying `M-02` by room executes `SUM(in_range_minutes) / SUM(monitored_minutes)` per room - mathematically correct.
2. **One definition, many consumers.** The Streamlit KPI page and (future) Power BI read the same YAML/views.
3. **Certification requires reconciliation.** A metric is `certified` only when a test compares it with an independent calculation of the same definition.
4. **Planned metrics are visible, not hidden.** They appear in the dictionary with their reason.
5. **No metric without an owner.**
6. **IDs are stable.** A changed meaning requires a new ID or a major version.

## 5. Metric inventory (19 entries: 16 implemented, 3 planned)

| ID | Metric | Status |
|---|---|---|
| M-01 | Safe Stock-Hours % (North Star candidate) | implemented |
| M-02 | Cold-Chain Compliance Rate | implemented |
| M-03 | Excursion Minutes | implemented |
| M-04 | Confirmed Breach Incidents | implemented |
| M-05 | Alert Precision | implemented |
| M-06 | Mean Time to Acknowledge | implemented (certified) |
| M-07 | Mean Time to Resolve | implemented |
| M-08 | Sensor Availability | **planned** - needs an hourly sensor-health model |
| M-09 | Data Freshness | **planned** - wall-clock age is meaningless for a historical demo |
| M-10 | Average End-to-End Latency | implemented |
| M-11 | Late Event Rate | implemented |
| M-12 | Duplicate Deliveries | implemented |
| M-13 | Rejected Events | implemented |
| M-14 | Gross Profit - Commercial | implemented |
| M-15 | Gross Profit - Finance | implemented |
| M-16 | Spoilage Rate | implemented |
| M-17 | Excursion Degree-Minutes | implemented |
| M-18 | Dashboard Adoption (WAU) | **planned** - needs session tracking |
| M-19 | Mean Detection Latency | implemented |

## 6. Gross Profit resolution

The two definitions are both formal, named and reconciled:

- **M-14 Gross Profit - Commercial** = Revenue − COGS (the Sales definition).
- **M-15 Gross Profit - Finance** = Revenue − COGS − Logistics − Spoilage (the Finance definition).
- The **bridge** (M-14 − M-15) equals exactly the logistics plus spoilage cost lines, and a test asserts it.
- The KPI dictionary documents both and why they differ. Neither is presented as "the correct one"; the bridge makes the disagreement explicit and measurable.

## 7. Certification and tests

`tests/test_metrics.py` verifies:
- every implemented metric compiles and has a view;
- unknown dimensions and filter columns are rejected;
- planned metrics cannot be queried;
- each certified metric equals an independent calculation of the same definition;
- the Gross Profit bridge identity;
- ratio re-aggregation by dimension subset;
- branch filters are applied;
- the generated dictionary covers every metric.

## 8. Consumption

- **Streamlit:** the "Business KPIs" page calls the metrics API (`mt.query`). It is additive - the nine original pages are unchanged.
- **Power BI (conditional):** would read the `metric_*` views, so no definition is duplicated.

## 9. Known limitations

1. SQLite has no percentile aggregate; M-10 is an average. Percentile latency remains in the operational System health page (Python-computed).
2. M-05 alert precision is approximate (same-day confirmed incidents / alert attempts).
3. M-12 and M-13 are counts rather than rates, because a rate would need a denominator from a different source model.
4. Four metrics are planned (M-06, M-08, M-09, M-18) with documented reasons.
5. Commercial metrics depend on SYNTHETIC reference data - never presented as actual results.

## 10. Change control

Any change to a formula requires: a version increment, a tracker entry, re-run reconciliation tests, and regeneration of the KPI dictionary. Metric IDs are never reused for a different meaning.


# 6. Advanced BI Element - Scope and Evidence

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Tasks:** T-301 (scope decision), T-305 (evidence pack)
**Decision:** DEC-04 (approved) - the existing real-time capability is the mandatory advanced element; predictive tasks T-302 to T-304 are deferred.
**Date:** 2026-12-21

## 1. Requirement

Week 12 capstone checklist: "≥ 1 advanced element (predictive / GenAI / real-time)". Real-time is explicitly one of the three accepted options.

## 2. What the advanced element is

The Savanna Fresh system is a **real-time event-driven BI capability**:

- Kafka ingestion with keyed partitions and consumer groups.
- Event-time tumbling windows with watermarks and a late-event policy.
- A sustained-breach state machine with recovery hysteresis.
- Near-real-time alerting by SMS and a live nine-page dashboard.
- At-least-once delivery with idempotent, replay-safe writes.

## 3. Why it is "advanced" rather than just a dashboard

1. It processes unbounded streams under event-time semantics (not batch or simple polling).
2. It handles disorder, lateness, duplicates and invalid events explicitly and records them.
3. It has measurable latency and a demonstrated failure/recovery path.
4. It produces decisions (incidents, notifications) rather than only charts.

## 4. Evidence

| Evidence | Source |
|---|---|
| Automated tests (breach, windows, pipeline, schema, notifier, database, dashboard, simulator) | `reports\pytest-results-*.xml` |
| End-to-end latency (fresh run) | `reports\latency_result.json` |
| Consumer kill/restart recovery (fresh run) | `reports\recovery_test_result.json` |
| Dashboard screenshots | `evidence\final\` |
| Architecture | `docs\ARCHITECTURE.md` |
| Honest simulation statement | `README.md`, this document |

The fresh CAT 2 runs are recorded in section 6 (filled from the harness output, not from earlier reports).

## 5. Predictive analytics status

- **Deferred** under DEC-04: T-302, T-303 and T-304.
- Real-time already satisfies the mandatory requirement.
- If predictive work is later approved, it must be independently validated, must not change alert behaviour, and must be documented with a model card.
- No predictive model exists in the delivered system; nothing is claimed.

## 6. Fresh CAT 2 evidence run

Executed 2026-12-21 on the CAT 2 copy with the real Kafka broker running.

| Run | Command | Result |
|---|---|---|
| Latency | `python scripts\latency_test.py` | **n = 180** · e2e p50 **1,448 ms**, p95 **1,487 ms** (avg 1,461, max 1,604) · pipeline p50 1,061 ms, p95 1,147 ms |
| Recovery | `python scripts\recovery_test.py` | **PASSED** · 60 produced, 60 processed · lag 30 → 0 · 0 duplicate events · independent replay 60 |

Evidence: `evidence\cat2\p3\latency_result.json`, `latency_report.md`, `recovery_test_result.json`, `recovery_test_report.md`; reports in `reports\`.

The latency is higher than the 724/734 ms measured in the earlier Assignment 2 run - a different run on the same machine, with a 1-second dashboard observation interval. Both are real measurements of their own runs; neither is edited.

## 7. Limitations

- The data is simulated - no physical sensors.
- Single-node broker - durable against process crashes, not disk failure.
- Latency is quantised by the dashboard poll interval and includes producer batching.
- These numbers describe this machine, not a production deployment.


# 7. Governance and Ethics Annex - Savanna Fresh CAT 2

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


# 8. Kenya DPA (2019) Mapping, Privacy Notice and Breach Runbook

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


# 9. Fairness and Bias Assessment

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-406 (CP-05) - **revised** during final documentation review
**Method source:** Week 11 notes - demographic parity, equal opportunity, four-fifths heuristic, proxy investigation, model card.
**Reproducible by:** `python scripts/fairness_assessment.py` → `reports/fairness_results.json`.

## 1. Applicability analysis (done before any metrics)

| Fairness concept | Applies here? | Reason |
|---|---|---|
| Demographic parity / equal opportunity | **No, not directly** | The subjects are storage rooms and branches, not people. No demographic attributes are collected and no model decides about a person. |
| Four-fifths heuristic | **Partly - with a direction caveat** | Can screen whether rooms/branches receive systematically different alert rates, but alerts are a burden, not a benefit (see §3). |
| Proxy-feature investigation | **Only if a model is added** | A temperature model could proxy room type or branch conditions. |
| Model card | **Only if a predictive model is approved** - none exists (DEC-04). | |

This is not a demographic bias audit and makes no claim about fairness to people.

## 2. Metric definition and formula

- **Unit of analysis:** a storage room (or a branch), over the monitored period.
- **Numerator:** confirmed incidents (`fact_incident` rows linked to the group's dimension key).
- **Denominator:** monitored room-minutes - the time-weighted exposure from `mart_room_health_daily` (each reading weighted by the gap to the next, capped).
- **Rate:** `rate_g = 1000 × incidents_g / monitored_minutes_g` (incidents per 1,000 monitored minutes).
- **Four-fifths analogue (benefit direction):** `min(rate) / max(rate)` over groups with exposure.
- **Burden ratio:** `max(rate) / median(rate)` over groups with exposure.
- **Group flag:** a group with `rate > 1.25 × median` carries disproportionate load.
- **Groups included:** monitored_minutes > 0 - **including groups with zero incidents** (their rate is 0).
- **Groups excluded:** monitored_minutes = 0 (no exposure). Each exclusion is counted and named.

## 3. Why two indices (the correction)

The four-fifths rule comes from employment selection, where the outcome ("selected") is **beneficial**. Applied to alerts, that direction is wrong: an alert is a **burden**. A room with zero alerts is the *safest* room, not a disadvantaged one - so a low or zero four-fifths ratio is expected and is not by itself evidence of unfairness.

The earlier analysis applied the benefit-direction heuristic and also dropped zero-rate groups. Both are corrected here: zero-rate groups are now included in the four-fifths figure, and the burden ratio is added as the meaningful screening index. The old 0.70 figure is retained as a named index ("non-zero groups only") for continuity, not as the headline.

## 4. Actual calculation (measured 2026-12-21)

**By storage room** - 4 groups, 0 excluded:

| Room | Incidents | Monitored minutes | Rate per 1,000 min |
|---|---:|---:|---:|
| Chilled Produce Room A | 0 | 1,158.37 | 0.0000 |
| Cold Room M-118 | 38 | 587.53 | 64.6775 |
| Dairy & Eggs Room | 53 | 573.73 | 92.3779 |
| Seafood Chiller | 82 | 1,167.38 | 70.2428 |

| Index | Value |
|---|---:|
| Minimum rate | 0.0000 |
| Maximum rate | 92.3779 |
| Median rate | 67.4602 |
| Four-fifths (benefit direction, all groups) | **0.0000** |
| Four-fifths (non-zero groups only - the earlier figure) | 0.7001 |
| Burden ratio (max / median) | **1.3694** |
| Groups above 1.25 x median (84.3252) | **Dairy & Eggs Room** |

**By branch** - 3 groups, 0 excluded:

| Branch | Incidents | Monitored minutes | Rate per 1,000 min |
|---|---:|---:|---:|
| BR-MSA | 82 | 1,167.38 | 70.2428 |
| BR-NBO | 53 | 1,732.10 | 30.5987 |
| BR-NKR | 38 | 587.53 | 64.6775 |

| Index | Value |
|---|---:|
| Four-fifths (all groups) | 0.4356 |
| Burden ratio (max / median) | 1.0860 |
| Groups above 1.25 x median | none |

## 5. Interpretation

- The four-fifths analogue of **0.0** by room is a mathematical consequence of one room having no alerts; read as a *benefit* index it would say "maximal inequity", which is misleading. The zero-alert room is the best-performing room.
- The meaningful finding is the **burden ratio of 1.37**: Dairy & Eggs Room receives about 37% more alerts per monitored minute than the median room, and is the only room above 1.25× the median. By branch, no group crosses that line (ratio 1.09); BR-NBO simply carries the least burden.
- The likely driver is **design inequity, not intent**: one global 8 °C threshold is applied to rooms with different target ranges (Seafood -1 to 4 °C, Chilled Produce 2-5 °C, Dairy 2-6 °C, Cold Room M-118 1-6 °C). Rooms with lower targets can drift far above target without alerting, while warmer-target rooms alert earlier relative to their range. The scripted simulator storylines also influence the counts.
- No claim is made that this is unfair to people, or that the disparity is proven to be caused by the threshold - it is a hypothesis consistent with the data.

## 6. Limitations

- Simulated data and scripted scenarios - not a real operational population.
- Small numbers (173 incidents over four rooms) make every index unstable.
- Monitored minutes depend on the time-weighting approximation.
- The burden ratio's 1.25 threshold is a screening convention, not a legal standard.
- No demographic data exists, so nothing is claimed about human fairness.

## 7. Corrections made to earlier documents

| Item | Before | After |
|---|---|---|
| Zero-rate groups in the four-fifths index | Excluded (0.70 reported as the headline) | Included; 0.0 reported as the benefit-direction value, 0.70 retained as the non-zero index |
| Disparity interpretation | "0.70 / 0.44 - disparity reported" | Burden reading: 1.37 by room (Dairy flagged), 1.09 by branch (none flagged) |
| Report, annex and presentation | Old figures | Regenerated from this document |

## 8. Recommendations and remediation

| # | Action | Type | Owner |
|---|---|---|---|
| 1 | Evaluate per-room thresholds derived from each room's target range (via `dim_rule`) instead of the global 8 °C rule | Business-rule change - **requires approval (DEC-01)** | Operations Lead |
| 2 | Re-run this assessment at every release and keep all indices (benefit direction, non-zero, burden) | Process | Data Steward |
| 3 | If a predictive model is approved, add a model card and group metrics | Conditional (DEC-04) | Data Engineer |
| 4 | Report the burden disparity in the capstone annex rather than hiding it | Documentation | Yvonne |

The approved 8 °C / 300 s business rule is **not changed**.


# 10. Corporate Data Ethics Charter - Savanna Fresh Cold-Chain BI

**Version:** 1.0 · **Effective:** 2026-12-21 · **Next review:** 2027-12-21
**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023 (Data & BI Owner)

## Preamble

This charter governs the collection, storage, analysis and use of data in the Savanna Fresh cold-chain Business Intelligence system. It exists so that the system's technical capability is matched by accountable, lawful and fair use. It applies to the operational stream, the analytical warehouse, the semantic layer, dashboards and any derived report.

## Article 1 - Purpose and lawful basis

Every dataset has a stated purpose and a recorded basis:

| Data | Purpose | Basis |
|---|---|---|
| Cold-chain temperature events (simulated) | Detect breaches and protect stock | Operational necessity - no personal data |
| SMS recipient number | Deliver breach alerts | Operator consent / legitimate interest, documented in the privacy notice |
| Audit-log actor | Accountability and security | Legitimate interest in system security |
| Synthetic commercial data | Analytics education and ROI modelling | Not personal data; clearly labelled synthetic |

No personal data is reused for a purpose other than the one recorded here.

## Article 2 - Classification and access

Data is classified Public / Internal / Confidential / Personal / Sensitive. Access follows least privilege through defined roles (executive viewer, operations analyst, data steward, administrator). Personal data is masked (never shown in full), branch-scoped roles are restricted to their branch, and small cells (n < 5) are suppressed. Credentials are never displayed or logged.

## Article 3 - Fairness commitments

We commit to measuring - not asserting - fairness:

- Group-level alert rates are computed for rooms and branches.
- The four-fifths heuristic is used as a screening tool (it is a heuristic, not a legal standard).
- Disparities trigger investigation of target-range and threshold design, with findings published even when unfavourable.
- If a predictive model is ever added, it must have a model card, group metrics and a documented human-review path.
- **Audit cadence:** fairness analysis at every major release and at least quarterly in operation.

## Article 4 - Human oversight

Automated alerts are **advisory**. They notify; they do not deny credit, employment or any other right. A human operator decides and acts on each alert. Any future automated decision affecting a person requires a documented human-review path (DPA s.35) before it is enabled.

## Article 5 - Transparency

- Every metric has a definition, formula, owner and lineage (`docs/capstone/KPI_DICTIONARY.md`).
- The definitions are machine-readable and version-controlled.
- Limitations and assumptions are documented next to results, not hidden in appendices.
- Synthetic data is labelled as synthetic in every table and report.

## Article 6 - Privacy and data-subject rights

Data is minimised, masked, aggregated and suppressed before display. Individuals may request access, correction, deletion or objection; requests are honoured within the documented procedure. Retention is limited and deletion propagates to derived tables by rebuild.

## Article 7 - Security and breach response

Secrets live only in the environment, excluded from version control. A breach is contained, assessed and - where a real risk exists - notified within 72 hours. The procedure is in `DPA_MAPPING.md` §6.

## Article 8 - Accountability and ownership

| Role | Named owner | Responsibility |
|---|---|---|
| Data & BI Owner (accountable) | Kenduiwa Cheruto Yvonne | Final decisions |
| Data Steward | Kenduiwa Cheruto Yvonne | Classification, quality, dictionary |
| Privacy & Security Lead | Kenduiwa Cheruto Yvonne (lecturer oversight) | DPA, access review, incidents |
| Ethics Reviewer | Lecturer / peer reviewer | Charter review, fairness sign-off |
| Independent Verifier | Peer reviewer / re-run of tests | Confirms claims |

A charter without owners is a PDF, not a control. Every commitment above has an owner and the annual review date at the top of this document.

## Article 9 - Amendment

Changes are versioned in Git, reviewed by the Ethics Reviewer and announced to users. Version 1.0 was authored on 2026-12-21 as part of the BIT 2401 CAT 2 capstone.


# 11. Business Value Framework - North Star, Balanced Scorecard and OKRs

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Task:** T-501 (CP-06)
**Sources:** Week 12 notes (KPI engineering, balanced scorecard, OKR linkage); `metrics/metrics.yml`; `docs/capstone/KPI_DICTIONARY.md`.

## 1. North Star metric

**M-01 Safe Stock-Hours %** - the capacity-weighted share of stored stock-hours kept within each room's target temperature range.

Current measured value on the demo data: **82.2%** (from the analytical warehouse).

Why it is a good North Star:

| Criterion | Assessment |
|---|---|
| Reflects real value (stock protection) | Yes - weights by room capacity, not by event count |
| Actionable by the team | Yes - excursions are directly operational |
| Leading, not merely lagging | Yes - moves before spoilage appears in finance |
| Not a vanity metric | Yes - not a count of users, alerts or downloads |
| Measurable today | Yes - computed from `mart_room_health_daily` |

**Alternatives considered and rejected as North Star:** spoilage rate (lagging, depends on sparse synthetic records), MTTA (process metric, better as a supporting KPI), weekly active users (vanity-prone for this system).

## 2. Balanced scorecard

| Perspective | Metric | ID | Leading / lagging | Current | Target |
|---|---|---|---|---|---|
| Financial | Gross Profit - Finance | M-15 | Lagging | KES 1,730,714 (SYNTHETIC) | Positive, improving |
| Financial | Gross Profit - Commercial | M-14 | Lagging | KES 1,993,360 (SYNTHETIC) | Positive |
| Financial | Spoilage Rate | M-16 | Lagging | 0.33% (SYNTHETIC) | < 5% |
| Financial | ROI / NPV | - | Lagging | See `BUSINESS_CASE.md` | Decision case |
| Customer | Safe Stock-Hours % (North Star) | M-01 | Leading | 82.2% | ≥ 95% |
| Customer | Alert Precision | M-05 | Leading | To monitor | ≥ 80% |
| Internal process | Compliance Rate | M-02 | Leading | Room range 33-100% | ≥ 95% |
| Internal process | Excursion Minutes | M-03 | Leading | Measured | Minimise |
| Internal process | MTTA | M-06 | Leading | Not yet observed | Minimise |
| Internal process | Mean Detection Latency | M-19 | Leading | Measured | Minimise |
| Internal process | Late Event Rate | M-11 | Leading | Measured | Monitor |
| Learning and growth | Dashboard Adoption (WAU) | M-18 (planned) | Leading | 0 | To set |
| Learning and growth | Certified metric coverage | - | Leading | 16 of 19 metrics | 100% of reported metrics |
| Learning and growth | Training completion | - | Leading | 0 | 80% of operators |

The scorecard balances lagging financial outcomes with leading operational and capability measures - a dashboard that only shows spoilage would be too late to act.

## 3. OKRs

**O1 - Establish a trusted cold-chain analytics layer.**
- KR1: 100% of reported metrics are certified with reconciliation tests.
- KR2: Data-quality pass rate ≥ 98%.
- KR3: Zero critical data incidents in the quarter.

**O2 - Reduce spoilage exposure.**
- KR1: Excursion minutes reduced against the measured baseline.
- KR2: MTTA below the agreed service level.
- KR3: Alert precision ≥ 80%.

**O3 - Drive adoption.**
- KR1: 80% of operators trained.
- KR2: Weekly active users at the agreed target (M-18).
- KR3: 100% of confirmed alerts acknowledged.

Targets are placeholders until the owner sets them with the lecturer or operations stakeholders; they are marked as such rather than presented as agreed.

## 4. Leading vs lagging and OKR linkage

- Leading: compliance, excursions, MTTA, detection latency, DQ, training.
- Lagging: spoilage rate, Gross Profit, NPV.
- OKR linkage: O1 funds the data and metrics (M-01 to M-19), O2 targets the leading indicators (M-02, M-03, M-06), O3 targets adoption (M-18, training). The financial lagging indicators (M-14 to M-16) are the outcome the OKRs aim at, not something an OKR should promise directly.

## 5. Governance of the KPI framework

- Every KPI has an owner, formula and certification status in the metric catalogue.
- Changes require a version increment and re-run of the reconciliation tests.
- The framework is reviewed at every release and annually with the charter.


# 12. Business Case - Cost Model, ROI and Sensitivity

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Tasks:** T-503 (TCO), T-504 (ROI), T-505 (sensitivity/Monte Carlo), T-506 (business case)
**Reproducible by:** `python scripts/roi_model.py` → `reports/roi_results.json`

## 1. Executive summary

The cold-chain analytics system has a **negative spoilage-only base case** under conservative assumptions: NPV **−KES 204,276**, no payback, probability of a positive NPV **0%**. This is an honest result, not a hidden one. The case turns positive when either a realistic perishable spoilage baseline (≥ **1.61%**) is measured, or the labour saved by replacing manual cold-room patrols is counted (NPV **+KES 124,660**, payback **22.5 months**).

**Recommendation:** before a full commercial commitment, run a 4-8 week measurement pilot to establish the real spoilage baseline and MTTA. The analytics and governance investment is justified in the meantime by decision quality and compliance, not by claimed savings.

## 2. Cost model (TCO)

| Cost | Value (KES) | Label | Basis |
|---|---:|---|---|
| Build (one-off) | 135,000 | **ASSUMPTION** | 45 person-days × KES 3,000/day |
| Annual run | 40,000 | **ASSUMPTION** | Hosting, SMS fees, maintenance |
| Licences | 0 | **VERIFIED** | All components open source; Power BI deferred (DEC-02) |
| Local infrastructure | 0 marginal | **VERIFIED** | Runs on the existing workstation |
| Training and change | not costed | **LIMITATION** | Would increase the build cost; omitted to avoid stacking assumptions |

## 3. Commercial baseline (SYNTHETIC)

From `data/reference/` (60 days, generator seed 42):

| Measure | Value | Label |
|---|---:|---|
| Annualised throughput at cost | KES 38,443,868 | **SYNTHETIC** |
| Annualised spoilage loss | KES 166,258 | **SYNTHETIC** |
| Baseline spoilage rate | **0.43%** | **SYNTHETIC** (calculated) |

These are generated values, **not Savanna Fresh actuals**. Real perishable spoilage is typically several percent, which is exactly why the baseline must be measured before the decision.

## 4. Benefit attribution design

| Tier | What | Status |
|---|---|---|
| 1 - directly measured | Detection latency (M-19), MTTA (M-06), excursion degree-minutes (M-17), acknowledgement rate | **Measurable now** from the system |
| 2 - modelled conversion | Degree-minutes → spoilage KES | **ASSUMPTION** (relative reduction × attribution) |
| 3 - production causal proof | Difference-in-differences across alert-enabled vs non-enabled branches, pre/post, on spoilage rate and stock loss | **Designed, not executed** (no real outcome data) |

DiD estimator: `DiD = (Y_A,post − Y_A,pre) − (Y_B,post − Y_B,pre)`. Benefit = DiD × throughput × value conversion. This is the Week 12 requirement ("causally attributed, not before/after anecdotes"). A simulation-level A/B is possible, but it proves the mechanism only - never real spoilage.

## 5. ROI results

### 5.1 Base case (spoilage only)

Inputs: T = 38.44M, baseline rate 0.43%, relative reduction 25%, attribution 0.5, K = 135,000, C = 40,000, r = 12%, n = 5.

| Output | Value |
|---|---:|
| Annual benefit (B) | KES 20,782 |
| Annual operating net (O = B − C) | KES −19,218 |
| Year-1 net (O − K) | KES −154,218 |
| Year-1 ROI | −88.1% |
| NPV (5 yr, 12%) | **KES −204,276** |
| Payback | never (O < 0) |

### 5.2 Monte Carlo (10,000 draws, seed 42)

Triangular uncertainty on the reduction, attribution, throughput and both cost lines.

| Measure | Result |
|---|---:|
| NPV P10 / P50 / P90 | KES −238,463 / −191,688 / −134,282 |
| P(NPV > 0) | **0.0%** |
| P(operating net > 0) | low |

### 5.3 One-way sensitivity (NPV, KES)

| Variant | NPV | Verdict changes? |
|---|---:|---|
| Relative reduction 50% | −129,361 | Still negative |
| Relative reduction 10% | −249,225 | Worse |
| Attribution 0.8 | −159,327 | Still negative |
| Build cost −30% | −163,776 | Still negative |
| Run cost −30% | −161,019 | Still negative |
| Discount rate 8% | −211,731 | Still negative |

Every spoilage-only variant stays NPV-negative.

### 5.4 Labour-saving scenario (separate, not the base case)

One hour per day of manual patrols × 365 × KES 250 = KES 91,250/yr (**ASSUMPTION**).

| Output | Value |
|---|---:|
| Annual benefit | KES 112,032 |
| Operating net | KES 72,032 |
| Year-1 net | KES −62,968 |
| Year-1 ROI | −36.0% |
| NPV | **+KES 124,660** |
| Payback | **22.5 months** |

### 5.5 Break-even

- **Baseline spoilage rate for NPV = 0:** **1.61%** with the current assumptions (vs 0.43% synthetic).
- Year-1 break-even effective reduction: 2.5 pp-equivalent at the same throughput and attribution.

## 6. The Week 12 course example - kept separate

> **ILLUSTRATIVE - course worked example, not Savanna Fresh results.** Throughput KES 24M/yr; spoilage 12% → 8%; saving KES 960K/yr; build KES 420K; run KES 180K; Year-1 net KES 360K; ROI 60%; payback ~6.5 months. At 2 pp: Year-1 net −KES 120K, payback ~17 months; at 6 pp: payback ~4 months.

The implemented formulas reproduce these figures exactly (ROI 60%, payback 6.46 months, −120K and 16.8 months, 4.0 months), which validates the maths - but the course figures are **not** evidence about Savanna Fresh and are never presented as such.

## 7. Decision recommendation

1. **Do not claim a positive ROI from spoilage alone** - the model says otherwise at the synthetic baseline.
2. **Measure first:** a 4-8 week pilot establishing the real spoilage baseline and MTTA would resolve the decisive unknown. At ≥1.61% baseline the spoilage-only case breaks even; with labour savings it is already NPV-positive.
3. **Separate the decisions:** the governance/metrics investment improves decision quality and compliance even where the narrow spoilage case is marginal.
4. Re-run `scripts/roi_model.py` after the pilot with measured figures; every replaced assumption should be labelled "MEASURED".

## 8. Limitations

- All commercial figures are SYNTHETIC or ASSUMPTIONS - no Savanna Fresh actuals exist.
- Attribution is a modelled factor, not a measured causal effect.
- Training and change costs are not included.
- The 5-year horizon and 12% discount rate are assumptions.
- Monte Carlo ranges are only as good as the chosen distributions.


# 13. ADKAR Change Management and Stakeholder Plan

**Owner:** Kenduiwa Cheruto Yvonne, SCT221-D1-0064/2023
**Tasks:** T-507 (ADKAR), T-508 (stakeholders)
**Sources:** Week 12 notes (ADKAR, resistance archetypes, adoption telemetry); Week 10 notes (operational BI, mobile-first).

## 1. Stakeholder analysis

| Stakeholder | Interest | Influence | Attitude | Strategy |
|---|---|---|---|---|
| Cold-room operators | Alerts they must act on; less manual checking | High (adopt/ignore) | Skeptical | Training, acknowledgement workflow, feedback loop |
| Branch supervisors | Spoilage, staffing | High | Supportive if numbers are clear | Show compliance and MTTA weekly |
| Branch managers | Cost and stock loss | Medium | Conditional | Business case, honest ROI, pilot results |
| Finance team | Gross Profit definition, ROI | High | Wary of another dashboard | Dual Gross Profit definitions with a bridge |
| Executive sponsor | Decision value, risk | High | Supportive | Answer-first pitch, governance annex |
| IT / data team | Maintenance, security | Medium | Neutral | Documentation, runbooks, tests |
| Customers | Food quality/safety | Low direct | Beneficial | Indirect benefit statement |
| Lecturer / reviewer | Academic quality | High (grade) | Assessor | Evidence, honest limitations, rubric traceability |

Power/interest summary: operators and finance carry the real adoption risk; the sponsor and the lecturer control the decision.

## 2. ADKAR plan

| Stage | Objective | Actions | Owner | Measure of success |
|---|---|---|---|---|
| **A**wareness | Everyone understands why the change matters | Cost-of-status-quo briefing: spoilage exposure, delayed detection, metric inconsistency; one-page problem statement | Sponsor | Pre-survey awareness score; attendance |
| **D**esire | Stakeholders want to take part | Branch champions; tie to their targets (fewer write-offs, less manual checking); recognition; address "another dashboard" fatigue | Sponsor + champions | Champion sign-up; desire score |
| **K**nowledge | Users know how to use it | KPI dictionary sessions, acknowledgment workflow, office hours, short videos | Yvonne | Training completion ≥ 80%; quiz pass |
| **A**bility | Users apply it day to day | Embed in workflow: acknowledge alerts, drill into room history; parallel run; support channel | Operations lead | % alerts acknowledged; task completion in pilot |
| **R**einforcement | The change sticks | Sunset manual Excel logs; adoption telemetry (WAU, MTTA, % decisions citing certified metrics); celebrate wins; quarterly review | Sponsor | Adoption trend; audit review |

## 3. Resistance archetypes and responses

| Archetype | What they say | Response |
|---|---|---|
| Comfort with Excel | "Excel is faster" | Certified export + embedded dashboard; show time saved |
| Distrust of the numbers | "I don't trust it" | Show lineage and the SQL behind each metric; dual Gross Profit bridge; reconcile with the old figures |
| Fear of judgement | "It threatens my judgement" | Human-in-the-loop decision rights; alerts are advisory; operator acknowledgement is recorded, not punitive |

## 4. Adoption phases

| Phase | Duration (indicative) | Activity | Exit criterion |
|---|---|---|---|
| 0 Baseline | 1-2 weeks | Measure current process, spoilage baseline, manual hours | Baseline recorded |
| 1 Pilot | 2-4 weeks | One branch; weekly feedback; fix issues | Users complete the workflow unaided |
| 2 Parallel run | 2-4 weeks | Old and new in parallel; reconcile | Numbers agree |
| 3 Scale | 4-8 weeks | Remaining branches; retire manual logs | All operators trained |
| 4 Steady state | Ongoing | Telemetry-driven improvement, quarterly review | Metrics in target range |

## 5. Adoption metrics

- Weekly active users (M-18, planned).
- Percentage of confirmed alerts acknowledged.
- Mean time to acknowledge (M-06).
- Training completion and quiz scores.
- Percentage of decisions citing a certified metric.
- Support tickets and satisfaction score.

## 6. Communication plan

| Audience | Message | Channel | Frequency |
|---|---|---|---|
| Operators | What changes for you, what to do when an alert arrives | Shift briefing + one-pager | Weekly during rollout |
| Supervisors | Compliance, MTTA, incident trends | Dashboard + email | Weekly |
| Finance/executives | Gross Profit bridge, ROI range | Business case + pitch | At decision milestones |
| All | Wins and lessons | Short newsletter | Monthly |

## 7. Honest limits

The "users" in this capstone are simulated roles - there is no real organisation to adopt the system. The plan documents who they would be, what would be measured and how, without inventing survey results or feedback. Any adoption figure in the capstone is a metric definition or a system measurement, never a claimed human outcome.


# 14. Results, Testing and Evidence

Every figure in this chapter comes from an executed run in the CAT 2 development copy, not from an earlier report.

## 14.1 Automated tests

| Item | Result |
|---|---|
| Full suite (`pytest -m "not integration"`) | **116 passed, 0 failed** |
| Analytics tests | 22 |
| Semantic-layer tests | 10 |
| Governance tests | 8 |
| ROI tests | 8 |
| Existing baseline tests | 68 (all still passing) |

The suite covers schema validation, event-time windows, breach detection, the simulator, the pipeline, the notifier, the database, the dashboard (Streamlit AppTest), the analytical warehouse, SCD2, data quality, reconciliation, metrics, governance and the ROI maths.

## 14.2 Analytical warehouse

| Item | Result |
|---|---|
| SQL models | 38 (13 Bronze, 9 Silver, 16 Gold) |
| Data-quality rules | **41 passed, 0 failed** |
| Reconciliation checks | **23 passed, 0 failed, 1 advisory warning** |
| Repeat builds | Byte-identical warehouse content (idempotency test) |
| SCD2 | Supplier history loaded (two versions) and a scripted change created a new version |
| Operational database | SHA-256 unchanged before and after every build |

The one warning is REC-30: committed broker offsets exceed the messages classified in the database, because offsets include replayed messages and earlier offset resets. It is advisory by design and is reported, not hidden.

## 14.3 Real-time capability

| Measure | Fresh CAT 2 result |
|---|---|
| End-to-end latency | n = 180; p50 **1,448 ms**, p95 **1,487 ms**, avg 1,461, max 1,604 |
| Pipeline latency | p50 1,061 ms, p95 1,147 ms |
| Consumer kill/restart | **PASSED** - 60 produced, 60 processed, lag 30 → 0, 0 duplicate events |
| Independent replay | 60 events replayed by a new consumer group |

These are higher than the 724/734 ms of the earlier Assignment 2 run - a different run on the same machine. Both are real measurements of their own runs; neither was edited.

## 14.4 Semantic layer

16 metrics certified (reconciled by tests), 3 planned with documented reasons. The Gross Profit bridge identity holds: Commercial − Finance = logistics + spoilage.

## 14.5 Governance

| Item | Result |
|---|---|
| Role-based metric access | Verified - an analyst cannot see commercial metrics |
| Branch row-level scope | Verified - requires a branch for scoped roles |
| Phone masking | Verified in Silver and in the dashboard data access |
| Small-cell suppression | Verified on a fixture; not triggered on demo data |
| Audit logging | Verified - page views and denials recorded |
| Fairness | Burden ratio 1.37 by room (Dairy & Eggs flagged), 1.09 by branch; benefit-direction four-fifths 0.00 / 0.44 - reported, not hidden |

## 14.6 Business value

The ROI model reproduces the course worked example exactly, which validates the formulas. Applied to the synthetic Savanna Fresh baseline it gives a negative base case (NPV −KES 204,276), a break-even spoilage baseline of 1.61%, and a positive NPV (+KES 124,660) when labour savings are included. Full analysis in Chapter 12.

## 14.7 How the results are verified

Each result is reproducible: `pytest`, `python -m app.analytics.build`, `python scripts/latency_test.py`, `python scripts/recovery_test.py`, `python scripts/roi_model.py`, `python scripts/fairness_assessment.py`. Evidence files are listed in Appendix C.

## 14.8 Dashboard evidence

![Operational dashboard - overview page](evidence/final/01_overview.png)

![Operational dashboard - alerts and incidents page](evidence/final/06_alerts_incidents.png)

These are captures of the nine-page operational console from the verified Assignment 2 system. The additive tenth page (Business KPIs) reads the semantic layer and is covered by automated AppTest rather than a screenshot.


# 15. Limitations and Future Work

## 15.1 Technical limitations

1. **Simulated data** - no physical sensors, MQTT gateway or hardware.
2. **Single-node Kafka** - durable against process crashes, not disk failure; no replication.
3. **SQLite** - adequate for the demo; a production warehouse would use a columnar or cloud warehouse.
4. **Full-refresh ELT** - incremental loading is documented but not enabled (volume does not require it).
5. **Surrogate keys** - non-SCD dimensions use `ROW_NUMBER()`, so a membership change needs a refresh.
6. **Approximations** - time-weighted minutes from discrete readings; monthly logistics allocated per day.
7. **No production authentication** - the role model is a demonstration, not identity management.
8. **Kafka on Windows** is not officially supported by Apache.

## 15.2 Analytical limitations

1. The commercial data is synthetic; no real Savanna Fresh figures exist.
2. The causal attribution factor is modelled, not measured; the production DiD design is documented but not executed.
3. The fairness analysis compares rooms and branches, not people.
4. MTTA has no real observations yet - only the test fixture.
5. The four-fifths disparity (0.70 / 0.44) is reported but not remediated, because remediation would change an approved business rule.

## 15.3 Academic unknowns

The lecturer's original CAT 2 brief, deadline, rubric, weighting, defence schedule and AI-assistance policy are unknown. Power BI, individual-vs-group submission and the acceptability of the four-room/8°C configuration remain open questions.

## 15.4 Deferred work

- T-207 Power BI report (DEC-02).
- T-302 to T-304 predictive analytics (DEC-04).

## 15.5 Future work

1. Measure the real spoilage baseline and MTTA in a pilot, then re-run the ROI model.
2. Per-room alert thresholds if the lecturer/owner approves (would address the fairness finding).
3. Production identity and access management.
4. Power BI or another served BI layer over the metric views.
5. Incremental ELT if event volume grows.
6. Real sensors over MQTT with TLS.


# 16. Conclusion

The capstone started from a working real-time cold-chain system and turned it into a governed BI product. The operational streaming path - the system's genuine advanced element - was preserved and re-verified: fresh latency (p50 1,448 ms / p95 1,487 ms) and a full consumer failure/recovery cycle (60/60 events, zero duplicates) were measured during the capstone, not quoted from earlier reports.

Around it, the project added what the course requires and the original system lacked: an ELT analytical warehouse with a star schema and SCD2 dimensions (including the Supplier dimension named in the Assignment 1 brief), a semantic layer with a KPI dictionary that resolves the Gross Profit conflict by defining both metrics and testing the bridge between them, the mandatory governance and ethics annex backed by working controls, and a business-value package with a reproducible ROI model, sensitivity and Monte Carlo analysis, and an ADKAR plan.

The results are deliberately honest. The system passes 116 tests with 41 of 41 data-quality rules green. The fairness assessment found a genuine disparity and reported it. The ROI base case is negative at the synthetic spoilage baseline; the model identifies the 1.61% break-even and recommends measuring the real baseline before committing. The governance annex distinguishes what is implemented from what is proposed. Deferred work (Power BI, predictive analytics) is recorded with its decision reference and does not affect any mandatory requirement.

The BI maturity assessment scored the starting system 2.2 of 5 - strong timeliness, weak metric consistency, governance and culture. The work described in this report addresses precisely those weak dimensions. Remaining owner actions are the lecturer questions, the repository publication review, the demo video, peer review, submission and the defence.


# 17. References

## Course material

1. JKUAT, BIT 2401 Advanced Business Intelligence - course notes, Weeks 1-12 (`md2 notes - advanced bs intelligence.pdf`, `notes.docx`).
2. BIT 2401 CAT 2 assignment summary (`BIT 2401 CAT 2 assignment.pdf`).
3. BIT 2401 Assignment 1 brief - Modern Data Architecture & Semantic Layer Design (`BIT_2401_Assignment.pdf`).
4. Week 9 Lab 3 brief (Option B), reproduced in the course notes.

## Law and regulation

5. Kenya Data Protection Act, 2019 (Kenya Law, kenyalaw.org).
6. Kenya Data Protection (General) Regulations, 2021 - as summarised in the course notes.
7. Office of the Data Protection Commissioner, Kenya (odpc.go.ke).

## Standards, frameworks and academic sources

8. DAMA International, *DAMA-DMBOK2: Data Management Body of Knowledge*.
9. Kaplan, R. S. and Norton, D. P. (1992), "The Balanced Scorecard - Measures That Drive Performance", *Harvard Business Review*.
10. Minto, B., *The Pyramid Principle: Logic in Writing and Thinking*.
11. NIST, *AI Risk Management Framework*.
12. Prosci, ADKAR change-management model (prosci.com).
13. Wood, A. et al., *Differential Privacy: A Primer for a Non-Technical Audience*; OpenDP.
14. ProPublica (2016), "Machine Bias".

## Tools and technology

15. Apache Software Foundation, Apache Kafka documentation (kafka.apache.org), version 4.4.
16. SQLite Consortium, SQLite documentation (sqlite.org), including the backup API and WAL mode.
17. Streamlit documentation (docs.streamlit.io).
18. Plotly and pandas documentation.
19. Fairlearn (fairlearn.org) and AIF360 - referenced fairness tooling (not used in this implementation, since no model exists).

## Project documentation (internal)

20. `docs/ARCHITECTURE.md` - existing system architecture.
21. `docs/analytics/DATA_MODEL.md` - analytical model design.
22. `docs/analytics/METRIC_CATALOGUE.md` - semantic layer design.
23. `docs/capstone/GOVERNANCE_ETHICS_ANNEX.md` and the governance documents.
24. `docs/capstone/BUSINESS_CASE.md`, `BUSINESS_VALUE.md`, `ADKAR_PLAN.md`.
25. Reports 001-004 (workspace-level planning, audit and implementation records).


# Appendix A. KPI Dictionary - Savanna Fresh CAT 2

Generated from `metrics/metrics.yml` (`python -m app.analytics.metrics dictionary`).
Do not edit by hand. Every certified metric is reconciled to its underlying facts by the test suite.

## Certified metrics

| ID | KPI | Definition | Formula (SQL aggregate) | Grain | Dimensions | Owner | Target |
|---|---|---|---|---|---|---|---|
| M-01 | Safe Stock-Hours % | Capacity-weighted share of monitored stock-hours kept within the room target range. North Star candidate. | `100.0 * SUM(in_range_litre_minutes) / NULLIF(SUM(monitored_litre_minutes), 0)` | room_day | date, branch_id, room_name | Operations Lead | >= 95% |
| M-02 | Cold-Chain Compliance Rate | Share of monitored room-minutes inside the room target temperature range. | `100.0 * SUM(in_range_minutes) / NULLIF(SUM(monitored_minutes), 0)` | room_day | date, branch_id, room_name | Operations Lead | >= 95% |
| M-03 | Excursion Minutes | Total minutes outside the target range. | `SUM(excursion_minutes)` | room_day | date_key, storage_room_key | Operations Lead | minimise |
| M-04 | Confirmed Breach Incidents | Count of incidents that reached CONFIRMED status. | `SUM(is_confirmed)` | incident | date_key, storage_room_key, status | Operations Lead | investigate every incident |
| M-05 | Alert Precision | Confirmed incidents as a share of alert attempts on the same day (approximate - see limitations). | `100.0 * SUM(incidents_confirmed) / NULLIF(SUM(alert_attempts), 0)` | day | day | Operations Lead | >= 80% |
| M-06 | Mean Time to Acknowledge (MTTA) | Average minutes between incident confirmation and the first operator acknowledgement. | `AVG((julianday(acknowledged_at) - julianday(confirmed_at)) * 1440.0)` | incident | date_key, storage_room_key | Operations Lead | minimise |
| M-07 | Mean Time to Resolve | Average minutes between confirmation and resolution of an incident. | `AVG((julianday(resolved_at) - julianday(confirmed_at)) * 1440.0)` | incident | date_key | Operations Lead | minimise |
| M-10 | Average End-to-End Latency | Average measured event-to-dashboard latency in milliseconds. Includes dashboard-observation delay from periods when the dashboard was not running; percentile figures are in the operational System health page. | `AVG(e2e_latency_ms)` | event | date_key, mode | Data Engineer | p95 < 2 s during live operation |
| M-11 | Late Event Rate | Share of accepted events that arrived after their window closed. | `100.0 * SUM(is_late) / NULLIF(COUNT(*), 0)` | event | event_date | Data Engineer | monitor |
| M-12 | Duplicate Deliveries | Count of duplicate Kafka deliveries that were recorded and not stored twice. | `COUNT(*)` | delivery | - | Data Engineer | monitor |
| M-13 | Rejected Events | Count of events that failed validation and were quarantined with a reason. | `COUNT(*)` | event | - | Data Engineer | monitor |
| M-14 | Gross Profit - Commercial | Revenue minus cost of goods sold - the Sales team definition. | `SUM(gross_profit_commercial)` | sale | date_key, branch_key | Finance Lead | positive |
| M-15 | Gross Profit - Finance | Revenue minus COGS minus logistics minus spoilage - the Finance team definition. The difference from M-14 is exactly those two cost lines. | `SUM(gross_profit_finance)` | sale | date_key, branch_key | Finance Lead | positive |
| M-16 | Spoilage Rate | Spoilage value as a percentage of revenue (SYNTHETIC commercial data). | `100.0 * SUM(spoilage_value) / NULLIF(SUM(revenue), 0)` | sale | date_key | Finance Lead | < 5% |
| M-17 | Excursion Degree-Minutes | Temperature severity outside the target range - degree-minutes. The KES conversion is an explicit ROI assumption, not part of this metric. | `SUM(excursion_degree_minutes)` | room_day | date_key, storage_room_key | Operations Lead | minimise |
| M-19 | Mean Detection Latency | Average minutes between breach start and confirmation. | `AVG((julianday(confirmed_at) - julianday(started_at)) * 1440.0)` | incident | date_key | Operations Lead | minimise |

## Planned metrics (not yet computable)

| ID | KPI | Why planned |
|---|---|---|
| M-08 | Sensor Availability | Requires a supporting hourly sensor-health model; planned after CP-03. |
| M-09 | Data Freshness | Meaningless for a historical demo dataset; freshness is enforced as warehouse parity in the DQ suite instead. |
| M-18 | Dashboard Adoption (WAU) | Requires session/user tracking; planned with the adoption work in P5. |

## Notes

- Ratio metrics are always re-aggregated from source rows, never averaged from pre-aggregated ratios.
- Gross Profit is deliberately defined twice: Commercial (Revenue − COGS) and Finance (Revenue − COGS − Logistics − Spoilage). The difference between them is exactly the two cost lines.
- All commercial values come from SYNTHETIC reference data and are not Savanna Fresh actuals.


# Appendix B. Requirements Traceability

| Requirement group | Course source | Where addressed in this report | Evidence |
|---|---|---|---|
| A. Maturity audit and target architecture | CAT 2 brief item 2-3; Week 12 checklist | Chapters 2-3 | `MATURITY_AUDIT.md`, `TARGET_ARCHITECTURE.md` |
| B. ELT, data models and semantic layer | CAT 2 brief item 3; Weeks 3-4; Assignment 1 brief | Chapters 4-5 | 38 warehouse models, `DATA_MODEL.md`, `METRIC_CATALOGUE.md`, `KPI_DICTIONARY.md`, analytics tests |
| B-06 Gross Profit resolution | CAT 2 brief item 1 | Chapter 5 (metrics M-14/M-15) and Chapter 12 | Bridge identity test |
| C. Advanced BI element (real-time) | CAT 2 brief item 4; Week 12 checklist | Chapter 6 | `latency_result.json`, `recovery_test_result.json`, 68+ baseline tests |
| D. Governance and ethics annex | CAT 2 brief item 8; Week 11 (mandatory annex) | Chapters 7-10 | `GOVERNANCE_ETHICS_ANNEX.md`, `DPA_MAPPING.md`, `FAIRNESS_ASSESSMENT.md`, `DATA_ETHICS_CHARTER.md`, governance tests |
| E. Business value, ROI, change | CAT 2 brief items 5-7; Week 12 | Chapters 11-13 | `BUSINESS_VALUE.md`, `BUSINESS_CASE.md`, `roi_results.json`, `ADKAR_PLAN.md` |
| F. Submission package | CAT 2 brief section 2 | This report; repository; video; peer review; defence | Repository link, QA checklist |
| G. Prototype description (illustrative) | CAT 2 brief section 3 | Chapter 1 section 1.7 | Documented rationale in the planning record |

## Status summary

| Group | Status at this report |
|---|---|
| A | Delivered |
| B | Delivered (16 metrics certified, 3 planned) |
| C | Delivered (real-time); predictive deferred (DEC-04) |
| D | Delivered (annex complete; production gaps documented) |
| E | Delivered (honest negative base case) |
| F | Partly delivered - video, peer review, publication and submission are owner actions |
| G | Documented as illustrative |

## Open academic questions

1. Is Power BI compulsory? (DEC-02)
2. Is the submission individual or group-based? (DEC-03)
3. Is the four-room, 8°C, five-minute configuration acceptable? (DEC-01)
4. Deadline, rubric, weighting and defence schedule.
5. The lecturer's AI-assistance policy. (DEC-08)


# Appendix C. CAT 2 Evidence Register

Every verification result in this project points to an evidence file here or in the project's existing evidence folders.

| Evidence ID | Stage / task | Artifact | Location | Status |
|---|---|---|---|---|
| EV-P0-01 | T-002 baseline tests | pytest JUnit XML (68 passed) | `reports\pytest-results-cat2-baseline.xml` | Recorded |
| EV-P0-02 | T-002 baseline commit | Git commit `970bf57`, tag `cat2-baseline` | Local repository | Recorded |
| EV-P0-03 | T-002 secret scan | Secret scan output (CLEAN, 188 tracked files) | `evidence\cat2\p0\secret_scan.txt` | Recorded |
| EV-P0-04 | T-003 decision record | Architecture Decision Record | `docs\capstone\ADR.md` | Recorded |
| EV-P1-01 | T-101 to T-110 | Analytics build outputs and tests | `reports\` and `evidence\cat2\p1\` | Recorded - DQ and reconciliation results in `analytics_build_summary.json` |
| EV-P1-02 | T-111 | BI maturity audit | `docs\capstone\MATURITY_AUDIT.md` | Recorded |
| EV-P1-03 | T-112 | Target architecture | `docs\capstone\TARGET_ARCHITECTURE.md` | Recorded |
| EV-P2-01 | T-201 to T-206 | Semantic layer tests and KPI dictionary | `reports\pytest-results-cp03.xml`, `evidence\cat2\p2\` | Recorded |
| EV-P3-01 | T-301, T-305 | Fresh latency and recovery runs | `evidence\cat2\p3\latency_result.json`, `recovery_test_result.json` | Recorded |
| EV-P4-01 | T-401 to T-410 | Governance tests, fairness results, audit summary | `evidence\cat2\p4\` | Recorded |
| EV-P5-01 | T-501 to T-508 | ROI results, business case, full regression | `reports\roi_results.json`, `evidence\cat2\p5\` | Recorded |
| EV-P6-01 | T-601, T-606 | Consolidated report and QA checklist | `docs\capstone\CAPSTONE_REPORT.*`, `SUBMISSION_CHECKLIST.md` | Recorded |
| EV-P8-01 | T-604, T-608 | Defence deck and final regression | `evidence\cat2\p8\pytest-results-cp08.xml` | Recorded |
| EV-FINAL-01 | Final documentation | Warehouse summary of the final run | `evidence\cat2\final\warehouse_summary.json` | Recorded |
| EV-FINAL-02 | Final documentation | Final secret scan | `evidence\cat2\final\secret_scan.txt` | Recorded |

## Naming convention

`EV-<phase>-<seq>` - referenced from the progress tracker and from Report 004.

## Evidence rules

1. Evidence is a file (test XML/JSON, log, screenshot, document), not a statement.
2. Results are never edited after the fact - a failing run is kept and a new run is added.
3. Every evidence file is dated and traceable to the command that produced it.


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
