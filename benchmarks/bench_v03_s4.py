"""S4 Search margin at power: the Q4 margin at 1500 episodes on
the flipping seeds, the base seed, and the strongest positive seed.

Implements benchmarks/SCENARIO.md section 14 (S4). Run:
    python benchmarks/bench_v03_s4.py
Writes benchmarks/results/v03_s4.json.
"""

from __future__ import annotations

from typing import Any

from bench_robust_r2 import BOXES
from common import provenance, write_results
from scalepan import u01
from weitzman import CandidateBox, PandoraScheduler

EPISODES = 1500
SEEDS = [20261129, 20261201, 20261203, 20261205]


def run(base: int) -> dict[str, float]:
    boxes = [
        CandidateBox.uniform(name, cost, lo, hi) for name, cost, lo, hi in BOXES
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
    for base in SEEDS:
        cell = run(base)
        cells.append({"base_seed": base, **cell})
        print(
            f"seed={base}: pandora={cell['pandora_net']:.1f} "
            f"cheapest={cell['cheapest_first_net']:.1f} margin={cell['margin']:+.1f}"
        )
    payload: dict[str, object] = {
        "question": "S4 search margin at power",
        "scenario": "benchmarks/SCENARIO.md section 14 (S4)",
        "episodes": EPISODES,
        "cells": cells,
        "all_positive": all(c["margin"] > 0 for c in cells),
        **provenance(),
    }
    path = write_results("v03_s4.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
