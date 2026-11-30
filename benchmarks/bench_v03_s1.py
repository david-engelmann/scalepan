"""S1 Ladder gap anatomy: the Q2 gap across deceptive rate, seed,
and stream size, with the best static cutoff's identity per cell.

Implements benchmarks/SCENARIO.md section 14 (S1). Run:
    python benchmarks/bench_v03_s1.py
Writes benchmarks/results/v03_s1.json.
"""

from __future__ import annotations

from typing import Any

from bench_verification import CUTOFFS, make_policy
from common import BASE_SEED, judge_panel, provenance, write_results
from scalepan import u01

RATES = [0.06, 0.12, 0.20]
SEEDS = [BASE_SEED, 20261201, 20261202, 20261203, 20261204, 20261205]
SIZES = [600, 1200]


def build_stream(
    base: int, rate: float, n: int
) -> tuple[list[float], list[int], list[int]]:
    posteriors: list[float] = []
    outcomes: list[int] = []
    seeds: list[int] = []
    for t in range(n):
        y, deceptive, _ = judge_panel(base, t, rate)
        sb = base * 1000003 + t * 1000
        u = u01(sb + 20)
        if deceptive:
            p = 0.80 + 0.19 * u
        elif y == 0:
            p = 0.45 * u
        else:
            p = 0.55 + 0.45 * u
        posteriors.append(p)
        outcomes.append(y)
        seeds.append(sb + 77)
    return posteriors, outcomes, seeds


def main() -> None:
    cells: list[dict[str, Any]] = []
    for rate in RATES:
        for size in SIZES:
            for base in SEEDS:
                posteriors, outcomes, seeds = build_stream(base, rate, size)
                policy = make_policy()
                best_cutoff = 0.0
                best_static = -1e18
                ladder_net = 0.0
                audit_rate = 0.0
                for c in CUTOFFS:
                    rep = policy.evaluate_frontier(
                        posteriors, outcomes, seeds, static_cutoff=c
                    )
                    ladder_net = rep.net_utility
                    audit_rate = rep.audit_rate
                    if rep.static_net_utility > best_static:
                        best_static = rep.static_net_utility
                        best_cutoff = c
                cells.append(
                    {
                        "deceptive_rate": rate,
                        "n_tasks": size,
                        "base_seed": base,
                        "ladder_net": ladder_net,
                        "static_best_net": best_static,
                        "best_cutoff": best_cutoff,
                        "gap": ladder_net - best_static,
                        "ladder_audit_rate": audit_rate,
                    }
                )
                print(
                    f"rate={rate} n={size} seed={base}: gap={ladder_net - best_static:.1f} "
                    f"best_cutoff={best_cutoff:.2f} audit={audit_rate:.3f}"
                )
    payload: dict[str, object] = {
        "question": "S1 ladder gap anatomy",
        "scenario": "benchmarks/SCENARIO.md section 14 (S1)",
        "cells": cells,
        **provenance(),
    }
    path = write_results("v03_s1.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
