"""R2 Search margin sensitivity: Q4's Pandora margin under seed
and probe-cost variation.

Implements benchmarks/SCENARIO.md section 13 (R2). Run:
    python benchmarks/bench_robust_r2.py
Writes benchmarks/results/robust_r2.json.
"""

from __future__ import annotations

from typing import Any

from common import BASE_SEED, provenance, write_results
from scalepan import u01
from weitzman import CandidateBox, PandoraScheduler

EPISODES = 300
ALT_SEEDS = [20261201, 20261202, 20261203, 20261204, 20261205]
BOXES = [("fast_draft", 0.6, 55.0, 97.0), ("mid_solver", 2.0, 68.0, 98.0), ("deep_prover", 5.2, 78.0, 99.0)]


def run(base: int, cost_scale: float) -> dict[str, float]:
    boxes = [
        CandidateBox.uniform(name, cost * cost_scale, lo, hi)
        for name, cost, lo, hi in BOXES
    ]
    outcomes: list[list[float]] = []
    for e in range(EPISODES):
        sb = base * 1000003 + e * 1000
        outcomes.append(
            [55.0 + 42.0 * u01(sb + 1), 68.0 + 30.0 * u01(sb + 2), 78.0 + 21.0 * u01(sb + 3)]
        )
    rep = PandoraScheduler(boxes).evaluate_episodes(
        outcomes, cheapest_stop_threshold=85.0
    )
    return {
        "pandora_net": rep.weitzman_net_utility,
        "cheapest_first_net": rep.cheapest_first_net_utility,
        "margin": rep.weitzman_net_utility - rep.cheapest_first_net_utility,
    }


def main() -> None:
    cells: list[dict[str, Any]] = []
    for base in [BASE_SEED] + ALT_SEEDS:
        cell = run(base, 1.0)
        cells.append({"base_seed": base, "cost_scale": 1.0, **cell})
    for scale in [0.5, 2.0]:
        cell = run(BASE_SEED, scale)
        cells.append({"base_seed": BASE_SEED, "cost_scale": scale, **cell})
    payload: dict[str, object] = {
        "question": "R2 search margin sensitivity",
        "scenario": "benchmarks/SCENARIO.md section 13 (R2)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("robust_r2.json", payload)
    for c in cells:
        print(
            f"seed={c['base_seed']} scale={c['cost_scale']}: pandora={c['pandora_net']:.1f} "
            f"cheapest={c['cheapest_first_net']:.1f} margin={c['margin']:+.1f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
