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
