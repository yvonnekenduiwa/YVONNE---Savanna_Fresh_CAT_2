"""Tests for the ROI maths - formulas, units and the single build-cost deduction."""
from __future__ import annotations

from dataclasses import replace

import pytest

from app.analytics import roi

COURSE = roi.RoiInputs(
    throughput_at_cost=24_000_000,
    spoilage_reduction=0.04,
    attribution=1.0,
    build_cost=420_000,
    annual_run_cost=180_000,
    discount_rate=0.10,
    horizon_years=5,
)


def test_course_example_is_reproduced():
    result = roi.compute(COURSE)
    assert result["annual_benefit_kes"] == pytest.approx(960_000)
    assert result["annual_operating_net_kes"] == pytest.approx(780_000)
    assert result["year1_net_kes"] == pytest.approx(360_000)
    assert result["roi_year1_pct"] == pytest.approx(60.0)
    assert result["payback_months"] == pytest.approx(6.4615, abs=1e-3)
    assert result["break_even_p_year1_pp"] == pytest.approx(2.5)


def test_course_sensitivity_figures():
    assert roi.compute(replace(COURSE, spoilage_reduction=0.02))["year1_net_kes"] == pytest.approx(-120_000)
    assert roi.compute(replace(COURSE, spoilage_reduction=0.02))["payback_months"] == pytest.approx(16.8)
    assert roi.compute(replace(COURSE, spoilage_reduction=0.06))["payback_months"] == pytest.approx(4.0)


def test_annuity_factor():
    assert roi.annuity_factor(0.10, 5) == pytest.approx(3.790786769, rel=1e-6)
    assert roi.annuity_factor(0.0, 5) == 5


def test_npv_deducts_the_build_cost_exactly_once():
    result = roi.compute(COURSE)
    expected = 780_000 * roi.annuity_factor(0.10, 5) - 420_000
    assert result["npv_kes"] == pytest.approx(expected)
    # The double-deduction defect would give (O - K) * AF instead.
    assert result["npv_kes"] != pytest.approx((780_000 - 420_000) * roi.annuity_factor(0.10, 5))


def test_operating_cost_is_charged_every_year():
    # O already includes C; raising C must reduce NPV by exactly C * AF.
    more_cost = replace(COURSE, annual_run_cost=280_000)
    delta = roi.compute(COURSE)["npv_kes"] - roi.compute(more_cost)["npv_kes"]
    assert delta == pytest.approx(100_000 * roi.annuity_factor(0.10, 5))


def test_negative_operating_net_has_no_payback():
    result = roi.compute(replace(COURSE, spoilage_reduction=0.001))
    assert result["annual_operating_net_kes"] < 0
    assert result["payback_months"] is None


def test_monte_carlo_is_reproducible_and_bounded():
    inputs = roi.RoiInputs(1_000_000, 0.01, 0.5, 100_000, 10_000)
    first = roi.monte_carlo(inputs, draws=1000, seed=7)
    second = roi.monte_carlo(inputs, draws=1000, seed=7)
    assert first == second
    assert 0 <= first["probability_positive_npv"] <= 1
    assert first["npv_kes"]["p10"] <= first["npv_kes"]["p50"] <= first["npv_kes"]["p90"]


def test_commercial_baseline_from_reference_data(tmp_path):
    from tests.analytics_helpers import make_reference_dir

    reference = make_reference_dir(tmp_path / "reference")
    baseline = roi.load_commercial_baseline(reference)
    assert baseline["throughput_at_cost_annual_kes"] > 0
    assert 0 < baseline["baseline_spoilage_rate"] < 0.1
    assert "SYNTHETIC" in baseline["label"]
