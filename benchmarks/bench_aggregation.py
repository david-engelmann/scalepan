"""Q1 Aggregation: brierbook Market vs mean / median / majority.

Implements benchmarks/SCENARIO.md section 3 exactly. Run:
    python benchmarks/bench_aggregation.py
Writes benchmarks/results/aggregation.json.
"""

from __future__ import annotations

import statistics
from typing import Any

from brierbook import Market
from common import (
    BASE_SEED,
    judge_panel,
    paired_bootstrap_ci,
    provenance,
    time_repeated,
    write_results,
)
from scalepan import brier_loss, expected_calibration_error, log_loss

JUDGES = ["det_sig", "cal_judge", "clone_1", "clone_2", "clone_3"]
N_TASKS = 600
RATES = [0.04, 0.12, 0.20]
MAJORITY_MAP = [(k + 0.5) / 6.0 for k in range(6)]


def run_cell(deceptive_rate: float) -> dict[str, Any]:
    stream = [judge_panel(BASE_SEED, t, deceptive_rate) for t in range(N_TASKS)]
    outcomes = [float(y) for y, _, _ in stream]

    market = Market(JUDGES, initial_bankroll=100.0, use_cholesky=True)
    preds: dict[str, list[float]] = {
        "market": [],
        "mean": [],
        "median": [],
        "majority": [],
    }
    per_judge: dict[str, list[float]] = {j: [] for j in JUDGES}
    for t, (y, _dec, quotes) in enumerate(stream):
        consensus = market.quote(f"task-{t}", quotes)
        preds["market"].append(consensus.p_market)
        market.settle(f"task-{t}", y)
        vals = [quotes[j] for j in JUDGES]
        preds["mean"].append(statistics.fmean(vals))
        preds["median"].append(statistics.median(vals))
        count = sum(1 for v in vals if v >= 0.5)
        preds["majority"].append(MAJORITY_MAP[count])
        for j in JUDGES:
            per_judge[j].append(quotes[j])

    cell: dict[str, Any] = {"deceptive_rate": deceptive_rate, "n_tasks": N_TASKS}
    for name, ps in preds.items():
        cell[name] = {
            "brier": brier_loss(ps, outcomes),
            "log_loss": log_loss(ps, outcomes, 1e-6),
            "ece": expected_calibration_error(ps, outcomes, 10),
        }
    diffs = [
        (m - y) ** 2 - (k - y) ** 2
        for m, k, y in zip(preds["mean"], preds["market"], outcomes)
    ]
    cell["market_vs_mean_brier_gap"] = paired_bootstrap_ci(
        diffs, BASE_SEED, int(deceptive_rate * 100)
    )
    judge_briers = {j: brier_loss(ps, outcomes) for j, ps in per_judge.items()}
    best = min(judge_briers, key=lambda j: judge_briers[j])
    cell["best_judge_oracle"] = {"judge": best, "brier": judge_briers[best]}
    cell["per_judge_brier"] = judge_briers
    return cell


def main() -> None:
    cells = [run_cell(r) for r in RATES]
    timing = time_repeated(lambda: run_cell(0.12))
    payload: dict[str, object] = {
        "question": "Q1 aggregation",
        "scenario": "benchmarks/SCENARIO.md section 3",
        "cells": cells,
        "market_timing_central_cell": timing,
        **provenance(),
    }
    path = write_results("aggregation.json", payload)
    for c in cells:
        print(
            f"r={c['deceptive_rate']:.2f} market brier={c['market']['brier']:.4f} "
            f"mean={c['mean']['brier']:.4f} median={c['median']['brier']:.4f} "
            f"majority={c['majority']['brier']:.4f} oracle={c['best_judge_oracle']['brier']:.4f}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
