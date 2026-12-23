# Business Case - Cost Model, ROI and Sensitivity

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
