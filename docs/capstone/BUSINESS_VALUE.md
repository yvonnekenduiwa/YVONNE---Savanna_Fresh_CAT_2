# Business Value Framework - North Star, Balanced Scorecard and OKRs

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
