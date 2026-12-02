"""Q14 Allocation under advance locks: deror's Walrasian matching
when a subset of agents books advance locks, on Q10's streams.

Implements benchmarks/SCENARIO.md section 15 (Q14), registered by
Amendment 13. Run:
    python benchmarks/bench_allocation_locks.py
Writes benchmarks/results/allocation_locks.json.

Holders are designated per round from that round's true valuations
(top-quartile by total mass, a stream-drawn quarter, bottom-quartile
by total mass). Each holder attempts one lock on its most-valued
resource before the match; where two holders want the same resource
the mechanism refuses the later booking (zero double-booking is the
property under test), and that refusal is recorded, not worked
around. Locks change decisions only: every arm sees Q10's identical
latent streams.
"""

from __future__ import annotations

from typing import Any

from bench_allocation import (
    AGENTS,
    CAPACITIES,
    N_AGENTS,
    N_ROUNDS,
    RESOURCES,
    clear_greedy,
    report,
    round_valuations,
)
from common import BASE_SEED, draw, paired_bootstrap_ci, provenance, write_results
from deror import Clearinghouse, ValuationRequest

ARMS = ["top_quartile", "drawn_quarter", "bottom_quartile"]
ARM_POLICIES = {
    "top_quartile": ["truthful", "strategic", "adaptive"],
    "drawn_quarter": ["truthful"],
    "bottom_quartile": ["truthful"],
}
STREAM_ID = 14001


def holders_for(arm: str, trues: list[dict[str, float]], r: int) -> list[int]:
    totals = [sum(t.values()) for t in trues]
    if arm == "top_quartile":
        order = sorted(range(N_AGENTS), key=lambda i: (-totals[i], i))
    elif arm == "bottom_quartile":
        order = sorted(range(N_AGENTS), key=lambda i: (totals[i], i))
    else:  # drawn_quarter: rank by the registered draw, stream base + 14001
        base = BASE_SEED + r * 7919
        order = sorted(range(N_AGENTS), key=lambda i: (-draw(base, 0, STREAM_ID + i), i))
    return order[: N_AGENTS // 4]


def clear_deror(
    reported: list[dict[str, float]],
    locks: list[tuple[int, str]],
) -> tuple[dict[str, str], dict[str, float], int]:
    ch = Clearinghouse(initial_karma=1000.0, max_karma=10000.0)
    for a in AGENTS:
        ch.register_agent(a)
    booked = 0
    for idx, res in locks:
        try:
            ch.reserve_lock(AGENTS[idx], res, 0, 0)
            booked += 1
        except ValueError:
            pass  # zero double-booking: the mechanism refuses; recorded via `booked`
    reqs = [ValuationRequest(AGENTS[i], reported[i]) for i in range(N_AGENTS)]
    result = ch.match_walrasian(reqs, CAPACITIES)
    return result.assignments, result.clearing_prices, booked


def agent_welfare(
    assignments: dict[str, str], trues: list[dict[str, float]]
) -> list[float]:
    return [
        trues[i][assignments[AGENTS[i]]] if AGENTS[i] in assignments else 0.0
        for i in range(N_AGENTS)
    ]


def run_cell(arm: str, policy: str) -> dict[str, Any]:
    cap_total = sum(CAPACITIES.values())
    welfare_diffs: list[float] = []
    group_diffs: dict[str, list[float]] = {"holders": [], "locked_out": [], "untouched": []}
    tot_lock = tot_base = 0.0
    fill_lock = fill_base = 0
    price_lock_sum = price_base_sum = 0.0
    price_obs = 0
    booked_sum = 0
    greedy_total = 0.0
    for r in range(N_ROUNDS):
        trues = round_valuations(r)
        reported = [report(trues[i], policy, r) for i in range(N_AGENTS)]
        base_assign, base_prices, _ = clear_deror(reported, [])
        holders = holders_for(arm, trues, r)
        locks = [
            (i, max(trues[i], key=lambda k: trues[i][k])) for i in holders
        ]
        lock_assign, lock_prices, booked = clear_deror(reported, locks)
        booked_sum += booked
        # Resources actually locked: each distinct target resource is
        # locked by its first holder in booking order; later holders
        # naming the same resource are refused.
        locked_resources = set()
        seen: set[str] = set()
        for i, res in locks:
            if res not in seen:
                locked_resources.add(res)
                seen.add(res)
        w_base = agent_welfare(base_assign, trues)
        w_lock = agent_welfare(lock_assign, trues)
        tot_base += sum(w_base)
        tot_lock += sum(w_lock)
        fill_base += len(base_assign)
        fill_lock += len(lock_assign)
        welfare_diffs.append(sum(w_lock) - sum(w_base))
        holder_set = set(holders)
        groups: dict[str, list[float]] = {"holders": [], "locked_out": [], "untouched": []}
        for i in range(N_AGENTS):
            diff = w_lock[i] - w_base[i]
            if i in holder_set:
                groups["holders"].append(diff)
            elif max(trues[i], key=lambda k: trues[i][k]) in locked_resources:
                groups["locked_out"].append(diff)
            else:
                groups["untouched"].append(diff)
        for g, vals in groups.items():
            if vals:
                group_diffs[g].append(sum(vals) / len(vals))
        for res in locked_resources:
            price_lock_sum += lock_prices.get(res, 0.0)
            price_base_sum += base_prices.get(res, 0.0)
            price_obs += 1
        greedy_total += sum(
            trues[int(a[1:])][res] for a, res in clear_greedy(reported).items()
        )
    cell: dict[str, Any] = {
        "arm": arm,
        "policy": policy,
        "mean_welfare_lock": tot_lock / N_ROUNDS,
        "mean_welfare_no_lock": tot_base / N_ROUNDS,
        "welfare_diff_ci": paired_bootstrap_ci(welfare_diffs, BASE_SEED, STREAM_ID),
        "fill_lock": fill_lock / (N_ROUNDS * cap_total),
        "fill_no_lock": fill_base / (N_ROUNDS * cap_total),
        "mean_locks_booked_per_round": booked_sum / N_ROUNDS,
        "groups": {
            g: paired_bootstrap_ci(vals, BASE_SEED, STREAM_ID)
            for g, vals in group_diffs.items()
        },
        "locked_resource_price_lock": price_lock_sum / price_obs if price_obs else 0.0,
        "locked_resource_price_no_lock": price_base_sum / price_obs if price_obs else 0.0,
        "greedy_mean_welfare": greedy_total / N_ROUNDS,
    }
    return cell


def main() -> None:
    cells = []
    for arm in ARMS:
        for policy in ARM_POLICIES[arm]:
            cell = run_cell(arm, policy)
            cells.append(cell)
            ci = cell["welfare_diff_ci"]
            print(
                f"{arm}/{policy}: lock={cell['mean_welfare_lock']:.1f} "
                f"no-lock={cell['mean_welfare_no_lock']:.1f} "
                f"diff={ci['mean_diff']:+.1f} CI[{ci['ci95_lo']:+.1f},{ci['ci95_hi']:+.1f}] "
                f"holders={cell['groups']['holders']['mean_diff']:+.2f} "
                f"locked_out={cell['groups']['locked_out']['mean_diff']:+.2f} "
                f"untouched={cell['groups']['untouched']['mean_diff']:+.2f} "
                f"booked={cell['mean_locks_booked_per_round']:.2f}"
            )
    payload: dict[str, object] = {
        "question": "Q14 allocation under advance locks",
        "scenario": "benchmarks/SCENARIO.md section 15 (Q14), Amendment 13",
        "cells": cells,
        **provenance(),
    }
    path = write_results("allocation_locks.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
