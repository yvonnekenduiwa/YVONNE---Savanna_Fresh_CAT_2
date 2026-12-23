# Target BI Architecture - Savanna Fresh CAT 2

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
