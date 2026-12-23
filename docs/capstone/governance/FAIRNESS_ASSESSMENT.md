# Fairness and Bias Assessment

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
