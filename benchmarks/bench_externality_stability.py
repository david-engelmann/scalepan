"""Q17 Step size and price stability: pigou's classified steps
against the suite's fixed 0.125, on S2's construction.

Implements benchmarks/SCENARIO.md section 19. Run:
    python benchmarks/bench_externality_stability.py
Writes benchmarks/results/externality_stability.json.

The registered elasticity, computed by quadrature over the stream's
own value and demand distributions at the registered evaluation
price, is exactly zero on this construction: every request's value
density (value / demand, minimum 1/3) clears the price gate at any
price S2's loop reaches, so admitted usage does not respond to price
at the operating point. The package's classifiers validate
elasticity > 0 and refuse the input, so the theory arms cannot be
computed as registered. Per section 19 they are reported as
unmeasurable with the reason, never rescued by moving the
evaluation point or by substituting an epsilon. The 0.125 arm runs
as the construction check and must reproduce S2's observed loop.
"""

from __future__ import annotations

from typing import Any

from bench_externality import CAPACITY, N_EPOCHS, multiplier, welfare
from bench_robust_r5 import epoch_stream
from common import provenance, write_results
from pigou import (
    AdmissionRequest,
    CongestionController,
    ResourceDimension,
    classify_step_size,
    max_monotone_step_size,
    max_stable_step_size,
)

POLICIES = ["truthful", "strategic", "adaptive"]
EVAL_PRICE = 0.10
STEP_FIXED = 0.125
GRID_POINTS = 20001


def admitted_usage_curve(p: float) -> tuple[float, float]:
    """U(p) = E[d * 1(v >= p * d)] and U'(p) under the stream's
    registered distributions (value ~ U(5, 50), demand ~ U(3, 15),
    independent), by trapezoid quadrature over the demand grid.

    For fixed demand d, P(v >= p * d) is the uniform survival
    function on [5, 50]; its derivative in p is -d / 45 inside the
    support and zero outside it.
    """
    lo, hi = 3.0, 15.0
    h = (hi - lo) / (GRID_POINTS - 1)
    u_total = 0.0
    du_total = 0.0
    for j in range(GRID_POINTS):
        d = lo + j * h
        weight = h * (0.5 if j in (0, GRID_POINTS - 1) else 1.0)
        surv = min(1.0, max(0.0, (50.0 - p * d) / 45.0))
        u_total += weight * d * surv / (hi - lo)
        if 5.0 < p * d < 50.0:
            du_total += weight * d * (-d / 45.0) / (hi - lo)
    return u_total, du_total


def run_loop(policy: str, step: float) -> dict[str, Any]:
    """S2's observed loop at a given step size (bench_v03_s2 form)."""
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=step)]
    )
    total_welfare = 0.0
    total_admitted = 0
    prices: list[float] = []
    for e in range(N_EPOCHS):
        values, demands = epoch_stream(e)
        mult = multiplier(policy, e)
        prices.append(controller.quote().resource_prices["compute"])
        requests = [
            AdmissionRequest(id=f"r{i}", value=values[i] * mult, demands={"compute": demands[i]})
            for i in range(len(values))
        ]
        result = controller.clear_epoch(requests)
        admitted = set(result.admitted_ids)
        true_value = sum(values[i] for i in range(len(values)) if f"r{i}" in admitted)
        usage = sum(demands[i] for i in range(len(values)) if f"r{i}" in admitted)
        total_welfare += welfare(true_value, usage)
        total_admitted += len(admitted)
        controller.observe_epoch({"compute": usage})
    increments = [prices[i + 1] - prices[i] for i in range(len(prices) - 1)]
    late = increments[len(increments) // 2 :]
    oscillations = sum(
        1 for i in range(1, len(late)) if late[i] * late[i - 1] < 0
    )
    return {
        "mean_welfare_per_epoch": total_welfare / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "price_min": min(prices),
        "price_max": max(prices),
        "price_final": prices[-1],
        "oscillations_last_100": oscillations,
    }


def main() -> None:
    usage, dusage = admitted_usage_curve(EVAL_PRICE)
    elasticity = -EVAL_PRICE * dusage / usage if usage > 0 else 0.0
    if elasticity == 0.0:
        elasticity = 0.0  # normalize the -0.0 the formula produces

    min_density = min(
        v / d
        for e in range(N_EPOCHS)
        for v, d in zip(*epoch_stream(e), strict=True)
    )

    classifier: dict[str, Any] = {}
    for name, fn in (
        ("max_stable_step_size", max_stable_step_size),
        ("max_monotone_step_size", max_monotone_step_size),
    ):
        try:
            classifier[name] = {"value": fn(elasticity)}
        except ValueError as exc:
            classifier[name] = {"error": str(exc)}
    try:
        classifier["classify_step_size_at_fixed"] = {
            "value": classify_step_size(STEP_FIXED, elasticity)
        }
    except ValueError as exc:
        classifier["classify_step_size_at_fixed"] = {"error": str(exc)}

    unmeasurable_reason = (
        "elasticity computed as registered is 0.0 at the evaluation "
        "price 0.10: admitted usage does not respond to price at the "
        "operating point (minimum value density over the streams is "
        f"{min_density:.4f}, so the fee gate binds only above that "
        "density, and S2's price path stays below 0.101). The "
        "package classifiers validate elasticity > 0 and refuse the "
        "input, so no blessed or condemned step exists to run. "
        "Reported as unmeasurable under section 19, not rescued by "
        "moving the evaluation point or substituting an epsilon."
    )
    theory_arms = {
        arm: {"status": "unmeasurable", "reason": unmeasurable_reason}
        for arm in ("max_monotone", "max_stable", "condemned_4x_max_stable")
    }

    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        cells.append(
            {"policy": policy, "step_0.125": run_loop(policy, STEP_FIXED)}
        )

    payload: dict[str, object] = {
        "question": "Q17 step size and price stability",
        "scenario": "benchmarks/SCENARIO.md section 19 (Amendment 20)",
        "elasticity": {
            "method": "quadrature over the registered distributions",
            "evaluation_price": EVAL_PRICE,
            "admitted_usage": usage,
            "admitted_usage_derivative": dusage,
            "elasticity": elasticity,
            "min_density_over_streams": min_density,
        },
        "classifier": classifier,
        "registered_predictions": {
            "max_monotone_and_max_stable": "settle without sustained oscillation",
            "condemned_4x_max_stable": "oscillates or diverges",
            "status": "untestable_on_this_construction",
        },
        "theory_arms": theory_arms,
        "cells": cells,
        "verdict": (
            "unmeasurable as registered in the theory arms: the "
            "classifier's domain (elasticity > 0) does not cover this "
            "construction's operating point, where elasticity is "
            "identically zero. The 0.125 arm reproduces S2's "
            "observed loop as the construction check."
        ),
        **provenance(),
    }
    path = write_results("externality_stability.json", payload)
    print(
        f"elasticity at p={EVAL_PRICE}: {elasticity} "
        f"(U={usage:.4f}, U'={dusage:.4f}, min density {min_density:.4f})"
    )
    for name, entry in classifier.items():
        print(f"classifier {name}: {entry}")
    for c in cells:
        r = c["step_0.125"]
        print(
            f"{c['policy']}: step 0.125 welfare={r['mean_welfare_per_epoch']:.2f} "
            f"price max={r['price_max']:.5f} final={r['price_final']:.5f}"
        )
    print("theory arms: unmeasurable as registered (see JSON)")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
