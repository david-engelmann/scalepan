"""R6 Deviation regret across cost spreads: the Q9 grid at three
cost distributions.

Implements benchmarks/SCENARIO.md section 13 (R6). Run:
    python benchmarks/bench_robust_r6.py
Writes benchmarks/results/robust_r6.json.
"""

from __future__ import annotations

from typing import Any, Callable

from bench_deviation import GRID, N_AUCTIONS, N_BIDDERS, run_first_price, run_vcg
from common import BASE_SEED, draw, provenance, write_results

SPREADS = [(20.0, 40.0), (20.0, 80.0), (5.0, 95.0)]


def grid_cell(
    fn: Callable[[list[float], float], tuple[float, float]], lo: float, span: float
) -> dict[str, Any]:
    per_factor: dict[str, float] = {}
    for factor in GRID:
        total = 0.0
        for a in range(N_AUCTIONS):
            costs = [
                lo + span * draw(BASE_SEED, a, 200 + i) for i in range(N_BIDDERS)
            ]
            total += fn(costs, factor)[0]
        per_factor[str(factor)] = total / N_AUCTIONS
    truthful = per_factor["1.0"]
    best_factor = max(GRID, key=lambda f: per_factor[str(f)])
    return {
        "truthful_mean_utility": truthful,
        "best_factor": best_factor,
        "best_mean_utility": per_factor[str(best_factor)],
        "empirical_regret": max(0.0, per_factor[str(best_factor)] - truthful),
    }


def main() -> None:
    cells: list[dict[str, Any]] = []
    for lo, span in SPREADS:
        vcg = grid_cell(run_vcg, lo, span)
        fp = grid_cell(run_first_price, lo, span)
        cells.append(
            {
                "cost_lo": lo,
                "cost_span": span,
                "vcg_empirical_regret": vcg["empirical_regret"],
                "vcg_best_factor": vcg["best_factor"],
                "first_price_empirical_regret": fp["empirical_regret"],
                "first_price_best_factor": fp["best_factor"],
            }
        )
    payload: dict[str, object] = {
        "question": "R6 deviation regret across cost spreads",
        "scenario": "benchmarks/SCENARIO.md section 13 (R6)",
        "grid": GRID,
        "cells": cells,
        **provenance(),
    }
    path = write_results("robust_r6.json", payload)
    for c in cells:
        print(
            f"costs {c['cost_lo']:.0f}+{c['cost_span']:.0f}u: VCG regret="
            f"{c['vcg_empirical_regret']:.4f} (best x{c['vcg_best_factor']}) "
            f"first-price regret={c['first_price_empirical_regret']:.4f} "
            f"(best x{c['first_price_best_factor']})"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
