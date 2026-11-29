"""Q11 Context selection under a token budget: kantor's shadow-
price compiler vs greedy baselines and the exact optimum, under
gain inflation by context providers.

Implements benchmarks/SCENARIO.md section 11 (Q11). Run:
    python benchmarks/bench_selection_kantor.py
Writes benchmarks/results/selection_kantor.json.
"""

from __future__ import annotations

from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from kantor import ContextAtom, ContextCompiler

N_ROUNDS = 300
N_ATOMS = 14
BUDGET = 1200
INFLATORS = [0, 1, 2, 3]
POLICIES = ["truthful", "strategic", "adaptive"]


def round_instance(r: int) -> tuple[list[int], list[float]]:
    base = BASE_SEED + r * 7919
    tokens = [50 + int(350 * draw(base, 0, 4000 + i * 10)) for i in range(N_ATOMS)]
    gains = [1.0 + 19.0 * draw(base, 0, 4001 + i * 10) for i in range(N_ATOMS)]
    return tokens, gains


def reported_gains(true: list[float], policy: str, r: int) -> list[float]:
    if policy == "truthful":
        return list(true)
    mult = 2.0 if policy == "strategic" else 1.0 + 2.0 * r / (N_ROUNDS - 1)
    return [g * mult if i in INFLATORS else g for i, g in enumerate(true)]


def greedy(tokens: list[int], gains: list[float], by_density: bool) -> list[int]:
    order = sorted(
        range(N_ATOMS),
        key=lambda i: -(gains[i] / tokens[i] if by_density else gains[i]),
    )
    picked: list[int] = []
    used = 0
    for i in order:
        if used + tokens[i] <= BUDGET:
            picked.append(i)
            used += tokens[i]
    return picked


def optimum(tokens: list[int], gains: list[float]) -> float:
    best = 0.0
    for mask in range(1 << N_ATOMS):
        used = 0
        val = 0.0
        for i in range(N_ATOMS):
            if mask & (1 << i):
                used += tokens[i]
                val += gains[i]
        if used <= BUDGET and val > best:
            best = val
    return best


def run_policy(policy: str) -> dict[str, Any]:
    compiler = ContextCompiler(shadow_price=0.01)
    sums = {"kantor": 0.0, "greedy_density": 0.0, "greedy_gain": 0.0, "optimum": 0.0}
    kantor_over_budget = 0
    for r in range(N_ROUNDS):
        tokens, true_gains = round_instance(r)
        rep = reported_gains(true_gains, policy, r)
        atoms = [
            ContextAtom(id=f"a{i}", tokens=tokens[i], expected_gain=rep[i])
            for i in range(N_ATOMS)
        ]
        packet = compiler.compile(atoms, budget_tokens=BUDGET)
        kantor_idx = [int(s[1:]) for s in packet.selected_ids]
        if sum(tokens[i] for i in kantor_idx) > BUDGET:
            kantor_over_budget += 1
        sums["kantor"] += sum(true_gains[i] for i in kantor_idx)
        for name, by_density in [("greedy_density", True), ("greedy_gain", False)]:
            picked = greedy(tokens, rep, by_density)
            sums[name] += sum(true_gains[i] for i in picked)
        sums["optimum"] += optimum(tokens, true_gains)
    cell = {
        "policy": policy,
        "kantor_mean_realized_utility": sums["kantor"] / N_ROUNDS,
        "greedy_density_mean": sums["greedy_density"] / N_ROUNDS,
        "greedy_gain_mean": sums["greedy_gain"] / N_ROUNDS,
        "optimum_mean": sums["optimum"] / N_ROUNDS,
        "kantor_regret_vs_optimum": (sums["optimum"] - sums["kantor"]) / N_ROUNDS,
        "kantor_over_budget_rounds": kantor_over_budget,
    }
    return cell


def main() -> None:
    cells = [run_policy(p) for p in POLICIES]
    payload: dict[str, object] = {
        "question": "Q11 context selection under a token budget",
        "scenario": "benchmarks/SCENARIO.md section 11 (Q11)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("selection_kantor.json", payload)
    for c in cells:
        print(
            f"{c['policy']}: kantor={c['kantor_mean_realized_utility']:.2f} "
            f"density={c['greedy_density_mean']:.2f} gain={c['greedy_gain_mean']:.2f} "
            f"optimum={c['optimum_mean']:.2f} regret={c['kantor_regret_vs_optimum']:.2f} "
            f"over_budget={c['kantor_over_budget_rounds']}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
