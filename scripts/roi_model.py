"""Business-value model for the Savanna Fresh CAT 2 capstone.

Builds the cost model (TCO), the ROI model, one-way sensitivity and a Monte
Carlo range from the SYNTHETIC commercial reference data. Every input is
labelled as SYNTHETIC, ASSUMPTION or CALCULATED. The Week 12 course example is
reproduced separately and labelled ILLUSTRATIVE.

Usage: python scripts/roi_model.py [--draws 10000]
Output: reports/roi_results.json (+ a printed summary).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.analytics import roi  # noqa: E402

# Every financial input, labelled. No value is presented as a measured result.
ASSUMPTIONS = {
    "relative_spoilage_reduction": {"value": 0.25, "label": "ASSUMPTION",
                                    "basis": "Share of the spoilage baseline avoided by earlier detection; range 10-50% tested."},
    "attribution_factor": {"value": 0.5, "label": "ASSUMPTION",
                           "basis": "Share of the reduction causally attributable to the alerting system (DiD design, P5)."},
    "build_cost_kes": {"value": 135000, "label": "ASSUMPTION",
                       "basis": "45 person-days x KES 3,000/day (rates and effort are estimates)."},
    "annual_run_cost_kes": {"value": 40000, "label": "ASSUMPTION",
                            "basis": "Hosting, SMS fees and maintenance for one year."},
    "discount_rate": {"value": 0.12, "label": "ASSUMPTION", "basis": "Cost of capital / opportunity cost."},
    "horizon_years": {"value": 5, "label": "ASSUMPTION", "basis": "Standard 5-year BI horizon."},
    "annual_labour_saved_kes": {"value": 91250, "label": "ASSUMPTION",
                                "basis": "One hour per day of manual cold-room patrols x 365 days x KES 250/hour. Shown only as a separate scenario, never in the base case."},
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference-dir", default=str(ROOT / "data" / "reference"))
    parser.add_argument("--out", default=str(ROOT / "reports" / "roi_results.json"))
    parser.add_argument("--draws", type=int, default=10000)
    args = parser.parse_args(argv)

    baseline = roi.load_commercial_baseline(args.reference_dir)
    baseline_rate = baseline["baseline_spoilage_rate"]
    a = ASSUMPTIONS["attribution_factor"]["value"]
    rel = ASSUMPTIONS["relative_spoilage_reduction"]["value"]
    K = ASSUMPTIONS["build_cost_kes"]["value"]
    C = ASSUMPTIONS["annual_run_cost_kes"]["value"]
    r = ASSUMPTIONS["discount_rate"]["value"]
    n = ASSUMPTIONS["horizon_years"]["value"]

    def make(relative=rel, attribution=a, throughput_mult=1.0, build=K, run=C, rate=r, other=0.0):
        return roi.RoiInputs(
            throughput_at_cost=baseline["throughput_at_cost_annual_kes"] * throughput_mult,
            spoilage_reduction=baseline_rate * relative,
            attribution=attribution,
            build_cost=build,
            annual_run_cost=run,
            discount_rate=rate,
            horizon_years=n,
            other_annual_benefit=other,
        )

    inputs = make()
    base = roi.compute(inputs)

    sensitivity = []
    variants = [
        ("relative spoilage reduction 10%", make(relative=0.10)),
        ("relative spoilage reduction 50%", make(relative=0.50)),
        ("attribution 0.3", make(attribution=0.3)),
        ("attribution 0.8", make(attribution=0.8)),
        ("throughput -25%", make(throughput_mult=0.75)),
        ("throughput +25%", make(throughput_mult=1.25)),
        ("build cost -30%", make(build=K * 0.7)),
        ("build cost +30%", make(build=K * 1.3)),
        ("run cost -30%", make(run=C * 0.7)),
        ("run cost +30%", make(run=C * 1.3)),
        ("discount rate 8%", make(rate=0.08)),
        ("discount rate 20%", make(rate=0.20)),
    ]
    for name, variant_inputs in variants:
        result = roi.compute(variant_inputs)
        sensitivity.append({
            "variant": name,
            "npv_kes": result["npv_kes"],
            "payback_months": result["payback_months"],
            "roi_year1_pct": result["roi_year1_pct"],
        })

    course = roi.RoiInputs(throughput_at_cost=24_000_000, spoilage_reduction=0.04, attribution=1.0,
                           build_cost=420_000, annual_run_cost=180_000, discount_rate=0.10, horizon_years=5)
    course_example = {
        "label": "ILLUSTRATIVE - Week 12 course worked example, not Savanna Fresh results",
        "base": roi.compute(course),
        "at_2pp": roi.compute(replace(course, spoilage_reduction=0.02)),
        "at_6pp": roi.compute(replace(course, spoilage_reduction=0.06)),
    }

    break_even_baseline_rate = (
        base["break_even_p_npv_pp"] / 100 / rel if base["break_even_p_npv_pp"] is not None else None
    )
    result = {
        "metadata": {"generated_by": "scripts/roi_model.py",
                     "note": "Assumptions are labelled; synthetic figures are not Savanna Fresh actuals."},
        "baseline": baseline,
        "assumptions": ASSUMPTIONS,
        "effective_spoilage_reduction_fraction": inputs.spoilage_reduction,
        "base_case": base,
        "with_labour_saving_scenario": roi.compute(
            make(other=ASSUMPTIONS["annual_labour_saved_kes"]["value"])),
        "sensitivity": sensitivity,
        "monte_carlo": roi.monte_carlo(inputs, draws=args.draws),
        "break_even": {
            "baseline_spoilage_rate_for_npv_zero": break_even_baseline_rate,
            "interpretation": "The spoilage baseline at which NPV = 0 with the current assumptions.",
        },
        "course_example": course_example,
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")

    print(f"baseline (SYNTHETIC): throughput KES {baseline['throughput_at_cost_annual_kes']:,.0f}/yr, "
          f"spoilage KES {baseline['spoilage_loss_annual_kes']:,.0f}/yr ({baseline_rate*100:.2f}%)")
    print(f"base case: benefit KES {base['annual_benefit_kes']:,.0f}, O = KES {base['annual_operating_net_kes']:,.0f}, "
          f"NPV KES {base['npv_kes']:,.0f}, payback {base['payback_months']}, ROI1 {base['roi_year1_pct']}")
    print(f"Monte Carlo: NPV p10/p50/p90 = {result['monte_carlo']['npv_kes']}, "
          f"P(NPV>0) = {result['monte_carlo']['probability_positive_npv']:.1%}")
    print(f"course example (ILLUSTRATIVE): ROI1 {course_example['base']['roi_year1_pct']:.0f}%, "
          f"payback {course_example['base']['payback_months']:.2f} months")
    print(f"written: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
