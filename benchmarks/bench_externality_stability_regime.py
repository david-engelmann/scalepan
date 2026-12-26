"""Q19 Price stability in the classifier's home regime: pigou's
classified steps on a construction with elasticity well above 1.

Implements benchmarks/SCENARIO.md section 21. Run:
    python benchmarks/bench_externality_stability_regime.py
Writes benchmarks/results/externality_stability_regime.json.

The oscillation reading is the one Q18 applied and section 21
registers: at least 10 sign changes in price increments over the
last 100 epochs is sustained oscillation; reaching the dimension
maximum price bound is divergence. Arm (c) sits at the marginal
boundary (gain exactly 2), where sustained period-2 oscillation
matches its classification rather than falsifying it.
"""

from __future__ import annotations

import math
from typing import Any

from bench_externality import CAPACITY, N_EPOCHS, multiplier, welfare
from common import BASE_SEED, draw, paired_bootstrap_ci, provenance, write_results
from pigou import (
    AdmissionRequest,
    CongestionController,
    ResourceDimension,
    classify_step_size,
    max_monotone_step_size,
    max_stable_step_size,
)

POLICIES = ["truthful", "strategic", "adaptive"]
N_REQUESTS = 60
EVAL_PRICE = 0.10
STEP_FIXED = 0.125
GRID_POINTS = 20001
OSCILLATION_THRESHOLD = 10
FLOOR = 1e-6


def epoch_stream_regime(e: int) -> tuple[list[float], list[float]]:
    """Section 21's stream: Q13's offsets, values in [0.9, 1.1],
    demands in [9, 11]."""
    base = BASE_SEED + e * 7919
    values = [0.9 + 0.2 * draw(base, 0, 5000 + i * 10) for i in range(N_REQUESTS)]
    demands = [9.0 + 2.0 * draw(base, 0, 5001 + i * 10) for i in range(N_REQUESTS)]
    return values, demands


def admitted_usage_curve(p: float) -> tuple[float, float]:
    """U(p) and U'(p) under value ~ U(0.9, 1.1), demand ~ U(9, 11)."""
    lo, hi = 9.0, 11.0
    h = (hi - lo) / (GRID_POINTS - 1)
    u_total = 0.0
    du_total = 0.0
    for j in range(GRID_POINTS):
        d = lo + j * h
        weight = h * (0.5 if j in (0, GRID_POINTS - 1) else 1.0)
        surv = min(1.0, max(0.0, (1.1 - p * d) / 0.2))
        u_total += weight * d * surv / (hi - lo)
        if 0.9 < p * d < 1.1:
            du_total += weight * d * (-d / 0.2) / (hi - lo)
    return u_total, du_total


def run_loop(policy: str, step: float) -> dict[str, Any]:
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=step)]
    )
    epoch_welfare: list[float] = []
    total_admitted = 0
    total_below_fee = 0
    prices: list[float] = []
    first_above_10x: int | None = None
    for e in range(N_EPOCHS):
        values, demands = epoch_stream_regime(e)
        mult = multiplier(policy, e)
        price = controller.quote().resource_prices["compute"]
        prices.append(price)
        if first_above_10x is None and price > 10 * FLOOR:
            first_above_10x = e
        requests = [
            AdmissionRequest(id=f"r{i}", value=values[i] * mult, demands={"compute": demands[i]})
            for i in range(len(values))
        ]
        result = controller.clear_epoch(requests)
        admitted = set(result.admitted_ids)
        true_value = sum(values[i] for i in range(len(values)) if f"r{i}" in admitted)
        usage = sum(demands[i] for i in range(len(values)) if f"r{i}" in admitted)
        epoch_welfare.append(welfare(true_value, usage))
        total_admitted += len(admitted)
        total_below_fee += result.rejected_below_fee
        controller.observe_epoch({"compute": usage})
    increments = [prices[i + 1] - prices[i] for i in range(len(prices) - 1)]
    late = increments[len(increments) // 2 :]
    oscillations = sum(1 for i in range(1, len(late)) if late[i] * late[i - 1] < 0)
    return {
        "mean_welfare_per_epoch": sum(epoch_welfare) / N_EPOCHS,
        "epoch_welfare": epoch_welfare,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "mean_below_fee_rejections_per_epoch": total_below_fee / N_EPOCHS,
        "price_min": min(prices),
        "price_max": max(prices),
        "price_final": prices[-1],
        "first_epoch_price_above_10x_floor": first_above_10x,
        "oscillations_last_100": oscillations,
        "oscillates": oscillations >= OSCILLATION_THRESHOLD,
        "diverges": max(prices) >= 0.99 * 1_000_000.0 or not math.isfinite(prices[-1]),
    }


def main() -> None:
    usage, dusage = admitted_usage_curve(EVAL_PRICE)
    elasticity = -EVAL_PRICE * dusage / usage if usage > 0 else 0.0
    if elasticity == 0.0:
        elasticity = 0.0

    # The classifier's predictions, fixed before any arm runs.
    predictions = {
        "max_monotone": "settles without sustained oscillation",
        "max_stable": (
            "marginal boundary: sustained period-2 oscillation matches "
            "its classification rather than falsifying it"
        ),
        "condemned_4x_max_stable": "oscillates or diverges",
        "oscillation_reading": (
            f"oscillates = at least {OSCILLATION_THRESHOLD} sign changes in "
            "price increments over the last 100 epochs; diverges = price "
            "reaches the dimension maximum price bound"
        ),
    }

    if elasticity <= 1.0:
        payload: dict[str, object] = {
            "question": "Q19 price stability in the classifier's home regime",
            "scenario": "benchmarks/SCENARIO.md section 21 (Amendment 22)",
            "elasticity": {"evaluation_price": EVAL_PRICE, "elasticity": elasticity},
            "registered_predictions": predictions,
            "verdict": (
                "unmeasurable as registered: the bench's quadrature does "
                "not reproduce an elasticity above 1."
            ),
            **provenance(),
        }
        path = write_results("externality_stability_regime.json", payload)
        print(f"elasticity {elasticity}: unmeasurable as registered; wrote {path}")
        return

    step_monotone = max_monotone_step_size(elasticity)
    step_stable = max_stable_step_size(elasticity)
    arms = {
        "step_0.125": STEP_FIXED,
        "max_monotone": step_monotone,
        "max_stable": step_stable,
        "condemned_4x_max_stable": 4.0 * step_stable,
    }

    arm_info: dict[str, Any] = {}
    runnable: dict[str, float] = {}
    for name, step in arms.items():
        info: dict[str, Any] = {
            "step_size": step,
            "classification": classify_step_size(step, elasticity),
        }
        try:
            ResourceDimension(
                "compute", CAPACITY, target_utilization=0.80, step_size=step
            )
        except ValueError as exc:
            info["status"] = "unmeasurable"
            info["construction_error"] = str(exc)
        else:
            info["status"] = "runnable"
            runnable[name] = step
        arm_info[name] = info

    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        runs = {name: run_loop(policy, step) for name, step in runnable.items()}
        base_welfare = runs["step_0.125"]["epoch_welfare"]
        cell: dict[str, Any] = {"policy": policy, "arms": {}}
        for name, run in runs.items():
            entry = {k: v for k, v in run.items() if k != "epoch_welfare"}
            if name != "step_0.125":
                diffs = [
                    w - b
                    for w, b in zip(run["epoch_welfare"], base_welfare, strict=True)
                ]
                entry["welfare_diff_vs_0.125"] = paired_bootstrap_ci(
                    diffs, BASE_SEED, 19001
                )
            cell["arms"][name] = entry
        cells.append(cell)

    def arm_cells(arm: str) -> list[dict[str, Any]]:
        return [c["arms"][arm] for c in cells if arm in c["arms"]]

    monotone_cells = arm_cells("max_monotone")
    condemned_cells = arm_cells("condemned_4x_max_stable")
    if monotone_cells and any(a["oscillates"] for a in monotone_cells):
        stability_verdict = (
            "the classifier's monotone prediction fails for its own "
            "blessed step in its home regime (falsification)"
        )
    elif condemned_cells and all(
        not a["oscillates"] and not a["diverges"] for a in condemned_cells
    ):
        stability_verdict = (
            "the classifier's instability prediction fails in its home "
            "regime (falsification)"
        )
    elif monotone_cells and condemned_cells:
        stability_verdict = (
            "the classifier's stability predictions hold in its home "
            "regime on this construction"
        )
    else:
        stability_verdict = (
            "predictions untestable in part: at least one theory arm "
            "was unmeasurable at construction"
        )

    payload = {
        "question": "Q19 price stability in the classifier's home regime",
        "scenario": "benchmarks/SCENARIO.md section 21 (Amendment 22)",
        "elasticity": {
            "method": "quadrature over the registered distributions",
            "evaluation_price": EVAL_PRICE,
            "admitted_usage": usage,
            "admitted_usage_derivative": dusage,
            "elasticity": elasticity,
        },
        "arms": arm_info,
        "registered_predictions": predictions,
        "cells": cells,
        "stability_verdict": stability_verdict,
        **provenance(),
    }
    path = write_results("externality_stability_regime.json", payload)
    print(
        f"elasticity {elasticity:.4f}: monotone step {step_monotone:.4f}, "
        f"stable step {step_stable:.4f}, condemned {4.0 * step_stable:.4f}"
    )
    for c in cells:
        line = f"{c['policy']}: "
        for name, a in c["arms"].items():
            line += (
                f"{name} w={a['mean_welfare_per_epoch']:.2f} "
                f"osc={a['oscillations_last_100']} div={a['diverges']} | "
            )
        print(line)
    print(f"stability verdict: {stability_verdict}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
