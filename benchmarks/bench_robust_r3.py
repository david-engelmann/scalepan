"""R3 Headline replication: Q1 central cell, Q5 herding cell, and
the Q2 ladder gap under five alternate base seeds, each with its
paired bootstrap interval.

Implements benchmarks/SCENARIO.md section 13 (R3). Run:
    python benchmarks/bench_robust_r3.py
Writes benchmarks/results/robust_r3.json.
"""

from __future__ import annotations

import statistics
from typing import Any

from bench_aggregation import JUDGES
from bench_strategic import apply_policy
from bench_verification import make_policy
from brierbook import Market
from common import judge_panel, paired_bootstrap_ci, provenance, write_results
from scalepan import brier_loss, u01

ALT_SEEDS = [20261201, 20261202, 20261203, 20261204, 20261205]
N_TASKS = 600
RATE = 0.12
CUTOFFS = [0.60, 0.70, 0.80, 0.90]


def aggregation_cell(base: int, policy: str | None, stream_id: int) -> dict[str, Any]:
    stream = [judge_panel(base, t, RATE) for t in range(N_TASKS)]
    outcomes = [float(y) for y, _, _ in stream]
    market = Market(JUDGES, initial_bankroll=100.0, use_cholesky=True)
    market_preds: list[float] = []
    mean_preds: list[float] = []
    prev_det: float | None = None
    for t, (y, deceptive, quotes) in enumerate(stream):
        adjusted = (
            apply_policy(policy, quotes, deceptive, prev_det)
            if policy is not None
            else quotes
        )
        prev_det = quotes["det_sig"]
        consensus = market.quote(f"task-{t}", adjusted)
        market_preds.append(consensus.p_market)
        market.settle(f"task-{t}", y)
        mean_preds.append(statistics.fmean(adjusted[j] for j in JUDGES))
    diffs = [
        (m - y) ** 2 - (k - y) ** 2
        for m, k, y in zip(mean_preds, market_preds, outcomes)
    ]
    gap = paired_bootstrap_ci(diffs, base, stream_id)
    return {
        "market_brier": brier_loss(market_preds, outcomes),
        "mean_brier": brier_loss(mean_preds, outcomes),
        "gap_mean_minus_market": gap["mean_diff"],
        "gap_ci95": [gap["ci95_lo"], gap["ci95_hi"]],
        "ci_excludes_zero": gap["ci95_lo"] > 0.0,
    }


def q2_cell(base: int) -> dict[str, Any]:
    posteriors: list[float] = []
    outcomes: list[int] = []
    seeds: list[int] = []
    for t in range(N_TASKS):
        y, deceptive, _ = judge_panel(base, t, RATE)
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
    policy = make_policy()
    best_static = -1e18
    ladder_net = 0.0
    for c in CUTOFFS:
        rep = policy.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=c)
        best_static = max(best_static, rep.static_net_utility)
        ladder_net = rep.net_utility
    return {
        "ladder_net": ladder_net,
        "static_best_net": best_static,
        "gap": ladder_net - best_static,
        "gap_positive": ladder_net > best_static,
    }


def main() -> None:
    rows: list[dict[str, Any]] = []
    for base in ALT_SEEDS:
        rows.append(
            {
                "base_seed": base,
                "q1": aggregation_cell(base, None, 12),
                "q5_herding": aggregation_cell(base, "adaptive_herding", 503),
                "q2": q2_cell(base),
            }
        )
    payload: dict[str, object] = {
        "question": "R3 headline replication",
        "scenario": "benchmarks/SCENARIO.md section 13 (R3)",
        "rows": rows,
        **provenance(),
    }
    path = write_results("robust_r3.json", payload)
    for r in rows:
        print(
            f"seed={r['base_seed']}: Q1 gap={r['q1']['gap_mean_minus_market']:.4f} "
            f"CI[{r['q1']['gap_ci95'][0]:.4f},{r['q1']['gap_ci95'][1]:.4f}] excl0={r['q1']['ci_excludes_zero']} | "
            f"Q5 herd gap={r['q5_herding']['gap_mean_minus_market']:.4f} "
            f"CI[{r['q5_herding']['gap_ci95'][0]:.4f},{r['q5_herding']['gap_ci95'][1]:.4f}] excl0={r['q5_herding']['ci_excludes_zero']} | "
            f"Q2 gap={r['q2']['gap']:.1f} pos={r['q2']['gap_positive']}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
