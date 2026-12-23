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
