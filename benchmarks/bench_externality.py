"""Q13 Externality pricing: pigou's dynamic congestion pricing vs
fixed-fee and free admission, under value inflation, plus the
package's Naor toll theory.

Implements benchmarks/SCENARIO.md section 12 (Q13). Run:
    python benchmarks/bench_externality.py
Writes benchmarks/results/externality.json.
"""

from __future__ import annotations

from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from pigou import AdmissionRequest, CongestionController, ResourceDimension, naor_toll

N_EPOCHS = 200
N_REQUESTS = 40
CAPACITY = 100.0
TARGET_USAGE = 80.0
FIXED_FEE = 1.0
POLICIES = ["truthful", "strategic", "adaptive"]
ARRIVAL_RATES = [2.0, 4.0, 6.0, 8.0]


def epoch_stream(e: int) -> tuple[list[float], list[float]]:
    base = BASE_SEED + e * 7919
    values = [5.0 + 45.0 * draw(base, 0, 5000 + i * 10) for i in range(N_REQUESTS)]
    demands = [2.0 + 8.0 * draw(base, 0, 5001 + i * 10) for i in range(N_REQUESTS)]
    return values, demands


def multiplier(policy: str, e: int) -> float:
    if policy == "strategic":
        return 1.5
    if policy == "adaptive":
        return 1.0 + 1.0 * e / (N_EPOCHS - 1)
    return 1.0


def welfare(admitted_values: float, usage: float) -> float:
    return admitted_values - 0.02 * max(0.0, usage - TARGET_USAGE) ** 2


def run_pigou(policy: str) -> dict[str, float]:
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=0.125)]
    )
    total_welfare = 0.0
    total_admitted = 0
    own_welfare = 0.0
    for e in range(N_EPOCHS):
        values, demands = epoch_stream(e)
        mult = multiplier(policy, e)
        requests = [
            AdmissionRequest(
                id=f"r{i}",
                value=values[i] * mult,
                demands={"compute": demands[i]},
            )
            for i in range(N_REQUESTS)
        ]
        result = controller.clear_epoch(requests)
        admitted = set(result.admitted_ids)
        true_value = sum(values[i] for i in range(N_REQUESTS) if f"r{i}" in admitted)
        usage = sum(demands[i] for i in range(N_REQUESTS) if f"r{i}" in admitted)
        total_welfare += welfare(true_value, usage)
        total_admitted += len(admitted)
        own_welfare += result.realized_net_welfare
    return {
        "mean_welfare_per_epoch": total_welfare / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "controller_realized_net_welfare_total": own_welfare,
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


def part_b() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for lam in ARRIVAL_RATES:
        sched = naor_toll(lam, 10.0, 20.0, 1.0)
        rows.append(
            {
                "arrival_rate": lam,
                "optimal_threshold": sched.optimal_threshold,
                "selfish_threshold": sched.selfish_threshold,
                "optimal_toll": sched.optimal_toll,
                "social_welfare_optimal": sched.social_welfare_optimal,
                "social_welfare_selfish": sched.social_welfare_selfish,
                "deadweight_loss_recovered": sched.deadweight_loss_recovered,
            }
        )
    return rows


def main() -> None:
    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        cell: dict[str, Any] = {"policy": policy}
        cell["pigou"] = run_pigou(policy)
        cell["fixed_fee"] = run_bench_side(policy, fixed_fee=True)
        cell["free"] = run_bench_side(policy, fixed_fee=False)
        cells.append(cell)
    payload: dict[str, object] = {
        "question": "Q13 externality pricing",
        "scenario": "benchmarks/SCENARIO.md section 12 (Q13)",
        "cells": cells,
        "part_b_naor": part_b(),
        **provenance(),
    }
    path = write_results("externality.json", payload)
    for c in cells:
        print(
            f"{c['policy']}: pigou={c['pigou']['mean_welfare_per_epoch']:.2f} "
            f"(adm {c['pigou']['mean_admissions_per_epoch']:.1f}, own welfare total "
            f"{c['pigou']['controller_realized_net_welfare_total']:.1f}) "
            f"fixed={c['fixed_fee']['mean_welfare_per_epoch']:.2f} "
            f"free={c['free']['mean_welfare_per_epoch']:.2f}"
        )
    for row in payload["part_b_naor"]:  # type: ignore[attr-defined]
        print(
            f"naor lam={row['arrival_rate']:.0f}: optimal thr={row['optimal_threshold']} "
            f"selfish thr={row['selfish_threshold']} toll={row['optimal_toll']:.3f} "
            f"welfare {row['social_welfare_selfish']:.3f} -> {row['social_welfare_optimal']:.3f} "
            f"recovered={row['deadweight_loss_recovered']:.3f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
