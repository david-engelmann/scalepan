"""R5 Pigou under load: Q13 at 60 requests per epoch and demands
scaled 1.5 times, where prices should bind.

Implements benchmarks/SCENARIO.md section 13 (R5). Run:
    python benchmarks/bench_robust_r5.py
Writes benchmarks/results/robust_r5.json.
"""

from __future__ import annotations

from typing import Any

from bench_externality import CAPACITY, FIXED_FEE, N_EPOCHS, TARGET_USAGE, multiplier, welfare
from common import BASE_SEED, draw, provenance, write_results
from pigou import AdmissionRequest, CongestionController, ResourceDimension

N_REQUESTS = 60
POLICIES = ["truthful", "strategic", "adaptive"]


def epoch_stream(e: int) -> tuple[list[float], list[float]]:
    base = BASE_SEED + e * 7919
    values = [5.0 + 45.0 * draw(base, 0, 5000 + i * 10) for i in range(N_REQUESTS)]
    demands = [1.5 * (2.0 + 8.0 * draw(base, 0, 5001 + i * 10)) for i in range(N_REQUESTS)]
    return values, demands


def run_pigou(policy: str) -> dict[str, Any]:
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=0.125)]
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
            for i in range(N_REQUESTS)
        ]
        result = controller.clear_epoch(requests)
        admitted = set(result.admitted_ids)
        true_value = sum(values[i] for i in range(N_REQUESTS) if f"r{i}" in admitted)
        usage = sum(demands[i] for i in range(N_REQUESTS) if f"r{i}" in admitted)
        total_welfare += welfare(true_value, usage)
        total_admitted += len(admitted)
    return {
        "mean_welfare_per_epoch": total_welfare / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "price_min": min(prices),
        "price_max": max(prices),
        "price_final": prices[-1],
    }


def run_bench_side(policy: str, fixed_fee: bool) -> dict[str, float]:
    total_welfare = 0.0
    total_admitted = 0
    for e in range(N_EPOCHS):
        values, demands = epoch_stream(e)
        mult = multiplier(policy, e)
        usage = 0.0
        admitted_value = 0.0
        admitted = 0
        for i in range(N_REQUESTS):
            if usage + demands[i] > CAPACITY:
                continue
            if fixed_fee and values[i] * mult < FIXED_FEE * demands[i]:
                continue
            usage += demands[i]
            admitted_value += values[i]
            admitted += 1
        total_welfare += welfare(admitted_value, usage)
        total_admitted += admitted
    return {
        "mean_welfare_per_epoch": total_welfare / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
    }


def main() -> None:
    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        cells.append(
            {
                "policy": policy,
                "pigou": run_pigou(policy),
                "fixed_fee": run_bench_side(policy, fixed_fee=True),
                "free": run_bench_side(policy, fixed_fee=False),
            }
        )
    payload: dict[str, object] = {
        "question": "R5 pigou under load",
        "scenario": "benchmarks/SCENARIO.md section 13 (R5)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("robust_r5.json", payload)
    for c in cells:
        print(
            f"{c['policy']}: pigou={c['pigou']['mean_welfare_per_epoch']:.2f} "
            f"(adm {c['pigou']['mean_admissions_per_epoch']:.1f}, price "
            f"{c['pigou']['price_min']:.4f}..{c['pigou']['price_max']:.4f}) "
            f"fixed={c['fixed_fee']['mean_welfare_per_epoch']:.2f} "
            f"free={c['free']['mean_welfare_per_epoch']:.2f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
