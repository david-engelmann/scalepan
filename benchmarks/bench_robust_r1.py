"""R1 Kantor separation: shadow-price and budget grids, and
overlap instances where density-greedy has no answer.

Implements benchmarks/SCENARIO.md section 13 (R1). Run:
    python benchmarks/bench_robust_r1.py
Writes benchmarks/results/robust_r1.json.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

from bench_selection_kantor import BUDGET, N_ATOMS, N_ROUNDS, round_instance
from common import provenance, write_results
from kantor import ContextAtom, ContextCompiler, OverlapPenalty

SHADOW_PRICES = [0.005, 0.01, 0.02, 0.04]
BUDGETS = [900, 1200, 1500]
OVERLAP_GROUP = [0, 1, 2, 3, 4]


def density_greedy(
    tokens: list[int], gains: list[float], budget: int
) -> list[int]:
    order = sorted(range(N_ATOMS), key=lambda i: -(gains[i] / tokens[i]))
    picked: list[int] = []
    used = 0
    for i in order:
        if used + tokens[i] <= budget:
            picked.append(i)
            used += tokens[i]
    return picked


def overlap_penalty_sum(picked: list[int], gains: list[float]) -> float:
    total = 0.0
    for i, j in combinations(sorted(set(picked) & set(OVERLAP_GROUP)), 2):
        total += 0.3 * min(gains[i], gains[j])
    return total


def main() -> None:
    grid_cells: list[dict[str, Any]] = []
    for budget in BUDGETS:
        greedy_total = 0.0
        kantor_totals = {sp: 0.0 for sp in SHADOW_PRICES}
        for r in range(N_ROUNDS):
            tokens, gains = round_instance(r)
            greedy_total += sum(
                gains[i] for i in density_greedy(tokens, gains, budget)
            )
            atoms = [
                ContextAtom(id=f"a{i}", tokens=tokens[i], expected_gain=gains[i])
                for i in range(N_ATOMS)
            ]
            for sp in SHADOW_PRICES:
                packet = ContextCompiler(shadow_price=sp).compile(
                    atoms, budget_tokens=budget
                )
                kantor_totals[sp] += sum(
                    gains[int(s[1:])] for s in packet.selected_ids
                )
        grid_cells.append(
            {
                "budget": budget,
                "greedy_density_mean": greedy_total / N_ROUNDS,
                "kantor_by_shadow_price": {
                    str(sp): kantor_totals[sp] / N_ROUNDS for sp in SHADOW_PRICES
                },
            }
        )

    overlap_cells: dict[str, Any] = {}
    for sp in [0.01, 0.02]:
        kantor_total = 0.0
        greedy_total = 0.0
        for r in range(N_ROUNDS):
            tokens, gains = round_instance(r)
            atoms = [
                ContextAtom(id=f"a{i}", tokens=tokens[i], expected_gain=gains[i])
                for i in range(N_ATOMS)
            ]
            penalties = [
                OverlapPenalty(f"a{i}", f"a{j}", 0.3 * min(gains[i], gains[j]))
                for i, j in combinations(OVERLAP_GROUP, 2)
            ]
            packet = ContextCompiler(shadow_price=sp).compile_with_overlaps(
                atoms, penalties, budget_tokens=BUDGET
            )
            picked = [int(s[1:]) for s in packet.selected_ids]
            kantor_total += sum(gains[i] for i in picked) - overlap_penalty_sum(
                picked, gains
            )
            greedy_picked = density_greedy(tokens, gains, BUDGET)
            greedy_total += sum(
                gains[i] for i in greedy_picked
            ) - overlap_penalty_sum(greedy_picked, gains)
        overlap_cells[str(sp)] = {
            "kantor_overlap_adjusted_mean": kantor_total / N_ROUNDS,
            "greedy_overlap_adjusted_mean": greedy_total / N_ROUNDS,
        }

    payload: dict[str, object] = {
        "question": "R1 kantor separation",
        "scenario": "benchmarks/SCENARIO.md section 13 (R1)",
        "grid_cells": grid_cells,
        "overlap_cells": overlap_cells,
        **provenance(),
    }
    path = write_results("robust_r1.json", payload)
    for c in grid_cells:
        print(
            f"budget={c['budget']}: greedy={c['greedy_density_mean']:.2f} "
            + " ".join(
                f"kantor@{sp}={v:.2f}" for sp, v in c["kantor_by_shadow_price"].items()
            )
        )
    for sp_key, oc in overlap_cells.items():
        print(
            f"overlap sp={sp_key}: kantor={oc['kantor_overlap_adjusted_mean']:.2f} "
            f"greedy={oc['greedy_overlap_adjusted_mean']:.2f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
