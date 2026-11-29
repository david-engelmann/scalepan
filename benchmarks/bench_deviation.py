"""Q9 Deviation profit as empirical regret: vickrey's VCG scoring
procurement vs a first-price contrast, under ask misreporting.

Implements benchmarks/SCENARIO.md section 10 (Q9) as adapted by
Amendment 6. Run:
    python benchmarks/bench_deviation.py
Writes benchmarks/results/deviation.json.
"""

from __future__ import annotations

from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from vickrey import AttributeBid, ScoreAuction

N_AUCTIONS = 2000
N_BIDDERS = 4
GRID = [0.9, 0.95, 1.0, 1.05, 1.1, 1.25, 1.5, 2.0]
BLOCK = 200


def auction_costs(a: int) -> list[float]:
    return [20.0 + 80.0 * draw(BASE_SEED, a, 200 + i) for i in range(N_BIDDERS)]


def run_vcg(costs: list[float], factor: float) -> tuple[float, float]:
    """(strategic bidder utility, welfare) under ScoreAuction."""
    auction = ScoreAuction()
    asks = [costs[0] * factor] + costs[1:]
    bids = [
        AttributeBid(f"b{i}", 1.0, 0.0, asks[i]) for i in range(N_BIDDERS)
    ]
    res = auction.clear(bids)
    if res.winner_id is None:
        return 0.0, 0.0
    winner = int(res.winner_id[1:])
    welfare = 100.0 - costs[winner]
    utility = res.clearing_payment - costs[0] if winner == 0 else 0.0
    return utility, welfare


def run_first_price(costs: list[float], factor: float) -> tuple[float, float]:
    asks = [costs[0] * factor] + costs[1:]
    winner = min(range(N_BIDDERS), key=lambda i: asks[i])
    welfare = 100.0 - costs[winner]
    utility = asks[0] - costs[0] if winner == 0 else 0.0
    return utility, welfare


MECHANISMS = {"vcg_second_price": run_vcg, "first_price": run_first_price}


def grid_cell(fn: Any) -> dict[str, Any]:
    per_factor: dict[str, dict[str, float]] = {}
    for factor in GRID:
        utils, welfares = [], []
        for a in range(N_AUCTIONS):
            u, w = fn(auction_costs(a), factor)
            utils.append(u)
            welfares.append(w)
        per_factor[str(factor)] = {
            "strategic_mean_utility": sum(utils) / len(utils),
            "mean_welfare": sum(welfares) / len(welfares),
        }
    truthful = per_factor["1.0"]["strategic_mean_utility"]
    best_factor = max(GRID, key=lambda f: per_factor[str(f)]["strategic_mean_utility"])
    best = per_factor[str(best_factor)]["strategic_mean_utility"]
    return {
        "per_factor": per_factor,
        "truthful_mean_utility": truthful,
        "best_factor": best_factor,
        "best_mean_utility": best,
        "empirical_regret": max(0.0, best - truthful),
    }


def adaptive_cell(fn: Any) -> dict[str, Any]:
    factor = 1.0
    utils: list[float] = []
    for block_start in range(0, N_AUCTIONS, BLOCK):
        block = [auction_costs(a) for a in range(block_start, block_start + BLOCK)]
        for costs in block:
            u, _w = fn(costs, factor)
            utils.append(u)
        totals = {
            f: sum(fn(costs, f)[0] for costs in block) for f in GRID
        }
        factor = max(GRID, key=lambda f: totals[f])
    return {
        "adaptive_mean_utility": sum(utils) / len(utils),
        "final_factor": factor,
    }


def main() -> None:
    cells: dict[str, Any] = {}
    for name, fn in MECHANISMS.items():
        cell = grid_cell(fn)
        cell.update(adaptive_cell(fn))
        cells[name] = cell
    payload: dict[str, object] = {
        "question": "Q9 deviation profit as empirical regret",
        "scenario": "benchmarks/SCENARIO.md section 10 (Q9), Amendment 6 form",
        "n_auctions_per_cell": N_AUCTIONS,
        "grid": GRID,
        "cells": cells,
        **provenance(),
    }
    path = write_results("deviation.json", payload)
    for name, c in cells.items():
        print(
            f"{name}: truthful={c['truthful_mean_utility']:.4f} "
            f"best={c['best_mean_utility']:.4f} at factor {c['best_factor']} "
            f"regret={c['empirical_regret']:.4f} "
            f"adaptive={c['adaptive_mean_utility']:.4f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
