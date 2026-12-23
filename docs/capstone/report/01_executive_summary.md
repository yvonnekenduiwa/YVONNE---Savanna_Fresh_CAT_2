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
