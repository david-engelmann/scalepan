"""Q10 Allocation clearing: deror's Walrasian matching vs a greedy
baseline, under truthful, strategic, and adaptive misreporting.

Implements benchmarks/SCENARIO.md section 10 (Q10) as adapted by
Amendment 6. Run:
    python benchmarks/bench_allocation.py
Writes benchmarks/results/allocation.json.
"""

from __future__ import annotations

from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from deror import Clearinghouse, ValuationRequest

RESOURCES = ["gpu", "cpu", "mem", "io"]
CAPACITIES = {"gpu": 2, "cpu": 3, "mem": 3, "io": 2}
N_AGENTS = 16
N_ROUNDS = 300
AGENTS = [f"a{i}" for i in range(N_AGENTS)]
POLICIES = ["truthful", "strategic", "adaptive"]


def round_valuations(r: int) -> list[dict[str, float]]:
    base = BASE_SEED + r * 7919
    return [
        {
            res: 5.0 + 60.0 * draw(base, 0, 3000 + i * 10 + j)
            for j, res in enumerate(RESOURCES)
        }
        for i in range(N_AGENTS)
    ]


def report(
    true_vals: dict[str, float], policy: str, r: int
) -> dict[str, float]:
    if policy == "truthful":
        return dict(true_vals)
    top = max(true_vals, key=lambda k: true_vals[k])
    if policy == "strategic":
        mult = 1.4
    else:  # adaptive grows across rounds
        mult = 1.0 + 0.6 * r / (N_ROUNDS - 1)
    return {
        k: (v * mult if k == top else v * 0.7) for k, v in true_vals.items()
    }


def clear_deror(reported: list[dict[str, float]]) -> dict[str, str]:
    ch = Clearinghouse(initial_karma=1000.0, max_karma=10000.0)
    for a in AGENTS:
        ch.register_agent(a)
    reqs = [ValuationRequest(AGENTS[i], reported[i]) for i in range(N_AGENTS)]
    return ch.match_walrasian(reqs, CAPACITIES).assignments


def clear_greedy(reported: list[dict[str, float]]) -> dict[str, str]:
    remaining = dict(CAPACITIES)
    out: dict[str, str] = {}
    for i in range(N_AGENTS):
        for res in sorted(RESOURCES, key=lambda k: -reported[i][k]):
            if remaining[res] > 0:
                out[AGENTS[i]] = res
                remaining[res] -= 1
                break
    return out


def run_policy(policy: str) -> dict[str, Any]:
    totals = {"deror": 0.0, "greedy": 0.0}
    fills = {"deror": 0, "greedy": 0}
    cap_total = sum(CAPACITIES.values())
    for r in range(N_ROUNDS):
        trues = round_valuations(r)
        reported = [report(trues[i], policy, r) for i in range(N_AGENTS)]
        for name, fn in [("deror", clear_deror), ("greedy", clear_greedy)]:
            assignments = fn(reported)
            fills[name] += len(assignments)
            totals[name] += sum(
                trues[int(a[1:])][res] for a, res in assignments.items()
            )
    return {
        "policy": policy,
        "deror_mean_welfare": totals["deror"] / N_ROUNDS,
        "greedy_mean_welfare": totals["greedy"] / N_ROUNDS,
        "deror_fill_rate": fills["deror"] / (N_ROUNDS * cap_total),
        "greedy_fill_rate": fills["greedy"] / (N_ROUNDS * cap_total),
        "no_trade_welfare": 0.0,
    }


def main() -> None:
    cells = [run_policy(p) for p in POLICIES]
    payload: dict[str, object] = {
        "question": "Q10 allocation clearing",
        "scenario": "benchmarks/SCENARIO.md section 10 (Q10), Amendment 6 form",
        "cells": cells,
        **provenance(),
    }
    path = write_results("allocation.json", payload)
    for c in cells:
        print(
            f"{c['policy']}: deror welfare={c['deror_mean_welfare']:.1f} "
            f"greedy={c['greedy_mean_welfare']:.1f} "
            f"deror fill={c['deror_fill_rate']:.3f} greedy fill={c['greedy_fill_rate']:.3f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
