# Metric Catalogue and Semantic Layer Design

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
