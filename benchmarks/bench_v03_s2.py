"""S2 Pigou prices exercised as designed: the epoch loop closed
through observe_epoch, under the R5 load.

Implements benchmarks/SCENARIO.md section 14 (S2). Run:
    python benchmarks/bench_v03_s2.py
Writes benchmarks/results/v03_s2.json.
"""

from __future__ import annotations

from typing import Any

from bench_externality import CAPACITY, N_EPOCHS, multiplier, welfare
from bench_robust_r5 import epoch_stream, run_bench_side
from common import provenance, write_results
from pigou import AdmissionRequest, CongestionController, ResourceDimension

POLICIES = ["truthful", "strategic", "adaptive"]
FLOOR = 1e-6


def run_loop(policy: str, observe: bool) -> dict[str, Any]:
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=0.125)]
    )
    total_welfare = 0.0
    total_admitted = 0
    prices: list[float] = []
    first_above_10x: int | None = None
    for e in range(N_EPOCHS):
        values, demands = epoch_stream(e)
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
        total_welfare += welfare(true_value, usage)
        total_admitted += len(admitted)
        if observe:
            controller.observe_epoch({"compute": usage})
    return {
        "mean_welfare_per_epoch": total_welfare / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "price_min": min(prices),
        "price_max": max(prices),
        "price_final": prices[-1],
        "first_epoch_price_above_10x_floor": first_above_10x,
    }


def main() -> None:
    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        cells.append(
            {
                "policy": policy,
                "observed_loop": run_loop(policy, observe=True),
                "clear_only": run_loop(policy, observe=False),
                "fixed_fee": run_bench_side(policy, fixed_fee=True),
                "free": run_bench_side(policy, fixed_fee=False),
            }
        )
    payload: dict[str, object] = {
        "question": "S2 pigou prices exercised as designed",
        "scenario": "benchmarks/SCENARIO.md section 14 (S2)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("v03_s2.json", payload)
    for c in cells:
        o = c["observed_loop"]
        print(
            f"{c['policy']}: observed welfare={o['mean_welfare_per_epoch']:.2f} "
            f"price {o['price_min']:.5f}..{o['price_max']:.5f} final={o['price_final']:.5f} "
            f"first>10x floor at epoch {o['first_epoch_price_above_10x_floor']} | "
            f"clear-only={c['clear_only']['mean_welfare_per_epoch']:.2f} "
            f"fixed={c['fixed_fee']['mean_welfare_per_epoch']:.2f} "
            f"free={c['free']['mean_welfare_per_epoch']:.2f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
