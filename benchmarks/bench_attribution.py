"""Q8 Attribution accuracy: harsanyi exact Shapley vs leave-one-out
and Monte Carlo at matched compute.

Implements benchmarks/SCENARIO.md section 10 (Q8). Run:
    python benchmarks/bench_attribution.py
Writes benchmarks/results/attribution.json.
"""

from __future__ import annotations

from itertools import combinations
from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from harsanyi import AgentNode, AttributionEngine, CoalitionObservation
from scalepan import exact_shapley

N_PLAYERS = 6
N_GAMES = 200
PLAYERS = [f"p{i}" for i in range(N_PLAYERS)]
MC_PERMS = [64, 256, 1024]


def game_values(g: int) -> tuple[str, list[float]]:
    """All 64 coalition values for game g, indexed by bitmask."""
    base = BASE_SEED + g * 7919
    values = [0.0] * (1 << N_PLAYERS)
    if g % 2 == 0:
        kind = "weighted_voting"
        weights = [1 + int(draw(base, 0, 1 + i) * 9) for i in range(N_PLAYERS)]
        quota = 0.5 * sum(weights)
        for mask in range(1 << N_PLAYERS):
            total = sum(weights[i] for i in range(N_PLAYERS) if mask & (1 << i))
            values[mask] = 1.0 if total >= quota else 0.0
    else:
        kind = "convex"
        a = [0.2 + draw(base, 0, 10 + i) for i in range(N_PLAYERS)]
        for mask in range(1 << N_PLAYERS):
            s = sum(a[i] for i in range(N_PLAYERS) if mask & (1 << i))
            values[mask] = s * s
    return kind, values


def run_game(g: int) -> dict[str, Any]:
    kind, values = game_values(g)
    nodes = [AgentNode(p) for p in PLAYERS]
    engine = AttributionEngine(nodes)
    obs = [
        CoalitionObservation(
            [PLAYERS[i] for i in range(N_PLAYERS) if mask & (1 << i)], values[mask]
        )
        for mask in range(1 << N_PLAYERS)
    ]
    exact_engine = engine.attribute_and_prune(obs).shapley_values
    exact_core = exact_shapley(values, N_PLAYERS)
    cross_check = max(
        abs(exact_engine[PLAYERS[i]] - exact_core[i]) for i in range(N_PLAYERS)
    )
    exact = [exact_engine[p] for p in PLAYERS]
    full = values[(1 << N_PLAYERS) - 1]
    loo = [
        full - values[((1 << N_PLAYERS) - 1) ^ (1 << i)] for i in range(N_PLAYERS)
    ]

    def mse(est: list[float]) -> float:
        return sum((e - x) ** 2 for e, x in zip(est, exact)) / N_PLAYERS

    entry: dict[str, Any] = {"kind": kind, "loo_mse": mse(loo), "mc_mse": {}}
    for perms in MC_PERMS:
        rep = engine.estimate_shapley_mc(obs, num_permutations=perms, seed=BASE_SEED + g)
        est = [rep.shapley_estimates[p] for p in PLAYERS]
        entry["mc_mse"][str(perms)] = mse(est)
    entry["cross_check_max_abs_diff"] = cross_check
    return entry


def main() -> None:
    entries = [run_game(g) for g in range(N_GAMES)]
    cells: list[dict[str, Any]] = []
    for kind in ["weighted_voting", "convex"]:
        sel = [e for e in entries if e["kind"] == kind]
        cell: dict[str, Any] = {
            "kind": kind,
            "n_games": len(sel),
            "loo_mse": sum(e["loo_mse"] for e in sel) / len(sel),
            "mc_mse": {
                p: sum(e["mc_mse"][p] for e in sel) / len(sel) for p in sel[0]["mc_mse"]
            },
            "evaluation_counts": {
                "exact": 64,
                "loo": 7,
                "mc_64": 64 * N_PLAYERS,
                "mc_256": 256 * N_PLAYERS,
                "mc_1024": 1024 * N_PLAYERS,
            },
        }
        cells.append(cell)
    payload: dict[str, object] = {
        "question": "Q8 attribution accuracy",
        "scenario": "benchmarks/SCENARIO.md section 10 (Q8)",
        "cells": cells,
        "max_cross_check_abs_diff": max(
            e["cross_check_max_abs_diff"] for e in entries
        ),
        **provenance(),
    }
    path = write_results("attribution.json", payload)
    for c in cells:
        print(
            f"{c['kind']}: loo_mse={c['loo_mse']:.6f} "
            + " ".join(f"mc{p}_mse={v:.6f}" for p, v in c["mc_mse"].items())
        )
    print(f"cross-check max abs diff: {payload['max_cross_check_abs_diff']:.2e}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
