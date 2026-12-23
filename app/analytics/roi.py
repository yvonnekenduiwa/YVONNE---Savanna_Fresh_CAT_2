"""ROI, payback, NPV and break-even maths for the Savanna Fresh capstone.

Implements the formula set defined in Report 003 v1.1 section 11.4:

    B  = T x p x a                    annual benefit
    O  = B - C                        annual operating net (C every year)
    N1 = O - K                        year-1 net (display)
    ROI_1 = N1 / (K + C) x 100         course-compatible year-1 ROI
    ROI_n = (nB - (K + nC)) / (K + nC) x 100
    NPV   = O x AF(n, r) - K           build cost deducted exactly ONCE
    PB    = K / O x 12                 months
    p1*   = (K + C) / (T x a)          break-even for year-1 net
    p*    = (C + K / AF(n,r)) / (T x a)  break-even for NPV

All money is in KES, payback in months, p and a are fractions.
"""
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np


@dataclass(frozen=True)
class RoiInputs:
    throughput_at_cost: float      # T, KES/yr
    spoilage_reduction: float      # p, fraction of throughput
    attribution: float             # a, 0-1
    build_cost: float              # K, KES
    annual_run_cost: float         # C, KES/yr
    discount_rate: float = 0.12     # r
    horizon_years: int = 5         # n
    other_annual_benefit: float = 0.0  # separately justified benefit (e.g. labour saved)

    @property
    def annual_benefit(self) -> float:
        return self.throughput_at_cost * self.spoilage_reduction * self.attribution + self.other_annual_benefit

    @property
    def annual_operating_net(self) -> float:
        return self.annual_benefit - self.annual_run_cost


def annuity_factor(discount_rate: float, years: int) -> float:
    if discount_rate == 0:
        return float(years)
    return (1 - (1 + discount_rate) ** -years) / discount_rate


def compute(inputs: RoiInputs) -> dict:
    """All derived figures. The build cost appears in N1 and NPV, never in O."""
    T, p, a = inputs.throughput_at_cost, inputs.spoilage_reduction, inputs.attribution
    K, C, r, n = inputs.build_cost, inputs.annual_run_cost, inputs.discount_rate, inputs.horizon_years
    B = inputs.annual_benefit
    O = inputs.annual_operating_net
    af = annuity_factor(r, n)
    denominator = K + n * C
    return {
        "annual_benefit_kes": B,
        "annual_operating_net_kes": O,
        "year1_net_kes": O - K,
        "roi_year1_pct": (O - K) / (K + C) * 100 if (K + C) else None,
        "roi_horizon_pct": (n * B - denominator) / denominator * 100 if denominator else None,
        "annuity_factor": af,
        "npv_kes": O * af - K,
        "payback_months": K / O * 12 if O > 0 else None,
        "break_even_p_year1_pp": (K + C) / (T * a) * 100 if T * a else None,
        "break_even_p_npv_pp": (C + K / af) / (T * a) * 100 if T * a else None,
    }


def monte_carlo(inputs: RoiInputs, draws: int = 10000, seed: int = 42) -> dict:
    """Triangular uncertainty around p, a, T, K and C. Returns NPV percentiles."""
    rng = np.random.default_rng(seed)

    def triangular(low: float, mode: float, high: float, size: int) -> np.ndarray:
        return rng.triangular(low, mode, high, size)

    p = triangular(0.4, 1.0, 2.0, draws) * inputs.spoilage_reduction
    a = np.minimum(triangular(0.6, 1.0, 1.6, draws) * inputs.attribution, 1.0)
    T = triangular(0.75, 1.0, 1.25, draws) * inputs.throughput_at_cost
    K = triangular(0.7, 1.0, 1.3, draws) * inputs.build_cost
    C = triangular(0.7, 1.0, 1.3, draws) * inputs.annual_run_cost

    O = T * p * a - C
    npv = O * annuity_factor(inputs.discount_rate, inputs.horizon_years) - K
    positive_net = O > 0
    payback = np.where(positive_net, K / np.where(positive_net, O, 1) * 12, np.nan)

    def percentiles(values: np.ndarray, qs=(10, 50, 90)) -> dict:
        finite = values[np.isfinite(values)]
        return {f"p{q}": float(np.percentile(finite, q)) for q in qs} if finite.size else {}

    return {
        "draws": draws,
        "seed": seed,
        "npv_kes": percentiles(npv),
        "payback_months": percentiles(payback),
        "probability_positive_npv": float((npv > 0).mean()),
        "probability_positive_operating_net": float(positive_net.mean()),
    }


def load_commercial_baseline(reference_dir: str | Path) -> dict:
    """Annualised throughput and spoilage loss from the SYNTHETIC reference data."""
    reference_dir = Path(reference_dir)

    def rows(name: str) -> list[dict]:
        with (reference_dir / name).open(newline="", encoding="utf-8") as handle:
            lines = [line for line in handle if line.strip() and not line.lstrip().startswith("#")]
        return list(csv.DictReader(lines))

    sales = rows("daily_sales.csv")
    spoilage = rows("spoilage_records.csv")
    days = len({row["sale_date"] for row in sales}) or 1
    factor = 365.0 / days
    throughput = sum(float(row["cogs"]) for row in sales) * factor
    spoilage_loss = sum(float(row["value"]) for row in spoilage) * factor
    return {
        "days_observed": days,
        "throughput_at_cost_annual_kes": throughput,
        "spoilage_loss_annual_kes": spoilage_loss,
        "baseline_spoilage_rate": spoilage_loss / throughput if throughput else None,
        "label": "SYNTHETIC reference data - not Savanna Fresh actuals",
    }
