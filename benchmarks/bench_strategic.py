"""Q5 Agent decision models: the aggregation panel under truthful,
adversarial, strategic, and adaptive reporting policies.

Implements benchmarks/SCENARIO.md section 8 (Amendment 2) exactly.
Run: python benchmarks/bench_strategic.py
Writes benchmarks/results/strategic.json.
"""

from __future__ import annotations

import statistics
from typing import Any

from brierbook import Market
from common import (
    BASE_SEED,
    clip,
    judge_panel,
    paired_bootstrap_ci,
    provenance,
    write_results,
)
from scalepan import brier_loss

JUDGES = ["det_sig", "cal_judge", "clone_1", "clone_2", "clone_3"]
CLONES = ["clone_1", "clone_2", "clone_3"]
N_TASKS = 600
RATE = 0.12
POLICIES = ["truthful", "adversarial_clones", "strategic_shading", "adaptive_herding"]


def apply_policy(
    policy: str,
    quotes: dict[str, float],
    deceptive: bool,
    prev_det: float | None,
) -> dict[str, float]:
    out = dict(quotes)
    if policy == "adversarial_clones" and deceptive:
        for c in CLONES:
            out[c] = 0.97
    elif policy == "strategic_shading":
        for j in JUDGES:
            out[j] = clip(out[j] + 0.25 * (out[j] - 0.5))
    elif policy == "adaptive_herding" and prev_det is not None:
        for c in CLONES:
            out[c] = prev_det
    return out


def run_policy(policy: str) -> dict[str, Any]:
    stream = [judge_panel(BASE_SEED, t, RATE) for t in range(N_TASKS)]
    outcomes = [float(y) for y, _, _ in stream]
    market = Market(JUDGES, initial_bankroll=100.0, use_cholesky=True)
    market_preds: list[float] = []
    mean_preds: list[float] = []
    prev_det: float | None = None
    for t, (y, deceptive, quotes) in enumerate(stream):
        adjusted = apply_policy(policy, quotes, deceptive, prev_det)
        prev_det = quotes["det_sig"]
        consensus = market.quote(f"task-{t}", adjusted)
        market_preds.append(consensus.p_market)
        market.settle(f"task-{t}", y)
        mean_preds.append(statistics.fmean(adjusted[j] for j in JUDGES))
    market_brier = brier_loss(market_preds, outcomes)
    mean_brier = brier_loss(mean_preds, outcomes)
    diffs = [
        (m - y) ** 2 - (k - y) ** 2
        for m, k, y in zip(mean_preds, market_preds, outcomes)
    ]
    return {
        "policy": policy,
        "market_brier": market_brier,
        "mean_brier": mean_brier,
        "market_minus_mean_brier": market_brier - mean_brier,
        "market_vs_mean_brier_gap": paired_bootstrap_ci(
            diffs, BASE_SEED, 500 + POLICIES.index(policy)
        ),
    }


def main() -> None:
    cells = [run_policy(p) for p in POLICIES]
    payload: dict[str, object] = {
        "question": "Q5 agent decision models",
        "scenario": "benchmarks/SCENARIO.md section 8",
        "deceptive_rate": RATE,
        "n_tasks": N_TASKS,
        "cells": cells,
        **provenance(),
    }
    path = write_results("strategic.json", payload)
    for c in cells:
        print(
            f"{c['policy']}: market={c['market_brier']:.4f} mean={c['mean_brier']:.4f} "
            f"gap={c['market_minus_mean_brier']:.4f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
