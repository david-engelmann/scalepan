"""S3 Kantor separation boundary: kantor's margin over
density-greedy across overlap penalty scale and group size.

Implements benchmarks/SCENARIO.md section 14 (S3). Run:
    python benchmarks/bench_v03_s3.py
Writes benchmarks/results/v03_s3.json.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

from bench_robust_r1 import density_greedy
from bench_selection_kantor import BUDGET, N_ATOMS, N_ROUNDS, round_instance
from common import provenance, write_results
from kantor import ContextAtom, ContextCompiler, OverlapPenalty

SCALES = [0.0, 0.15, 0.30, 0.50]
GROUP_SIZES = [3, 5, 8]
SHADOW_PRICE = 0.01


def adjusted(picked: list[int], gains: list[float], group: list[int], scale: float) -> float:
    total = sum(gains[i] for i in picked)
    for i, j in combinations(sorted(set(picked) & set(group)), 2):
        total -= scale * min(gains[i], gains[j])
    return total


def main() -> None:
    cells: list[dict[str, Any]] = []
    for scale in SCALES:
        for gsize in GROUP_SIZES:
            group = list(range(gsize))
            kantor_total = 0.0
            greedy_total = 0.0
            for r in range(N_ROUNDS):
                tokens, gains = round_instance(r)
                atoms = [
                    ContextAtom(id=f"a{i}", tokens=tokens[i], expected_gain=gains[i])
                    for i in range(N_ATOMS)
                ]
                penalties = [
                    OverlapPenalty(f"a{i}", f"a{j}", scale * min(gains[i], gains[j]))
                    for i, j in combinations(group, 2)
                ]
                packet = ContextCompiler(shadow_price=SHADOW_PRICE).compile_with_overlaps(
                    atoms, penalties, budget_tokens=BUDGET
                )
                picked = [int(s[1:]) for s in packet.selected_ids]
                kantor_total += adjusted(picked, gains, group, scale)
                greedy_picked = density_greedy(tokens, gains, BUDGET)
                greedy_total += adjusted(greedy_picked, gains, group, scale)
            km = kantor_total / N_ROUNDS
            gm = greedy_total / N_ROUNDS
            cells.append(
                {
                    "penalty_scale": scale,
                    "group_size": gsize,
                    "kantor_adjusted_mean": km,
                    "greedy_adjusted_mean": gm,
                    "margin": km - gm,
                }
            )
            print(f"scale={scale} group={gsize}: kantor={km:.2f} greedy={gm:.2f} margin={km-gm:+.2f}")
    payload: dict[str, object] = {
        "question": "S3 kantor separation boundary",
        "scenario": "benchmarks/SCENARIO.md section 14 (S3)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("v03_s3.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
