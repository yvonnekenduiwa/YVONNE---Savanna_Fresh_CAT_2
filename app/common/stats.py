"""Small statistics helpers shared by the dashboard and the latency harness."""
from __future__ import annotations


def percentile(values: list[float], p: float) -> float | None:
    """Linear-interpolated percentile (p in 0-100). None for an empty sample."""
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    k = (len(ordered) - 1) * (p / 100.0)
    lower = int(k)
    upper = min(lower + 1, len(ordered) - 1)
    frac = k - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * frac


def summary(values: list[float]) -> dict:
    if not values:
        return {"count": 0, "min": None, "max": None, "avg": None, "p50": None, "p95": None}
    return {
        "count": len(values),
        "min": min(values),
        "max": max(values),
        "avg": sum(values) / len(values),
        "p50": percentile(values, 50),
        "p95": percentile(values, 95),
    }
