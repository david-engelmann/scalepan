"""Q21 The pruner under costs: harsanyi's optimal coalition, pruned
set, deadweight list, and core excess under registered cost regimes.

Implements benchmarks/SCENARIO.md section 23. Run:
    python benchmarks/bench_attribution_prune.py
Writes benchmarks/results/attribution_prune.json.

The oracle is an independent bench-side argmax over the enumerated
ideals under the package's documented tie-break (a challenger wins
on a net greater by more than the tie epsilon 1e-12, or a net within
the epsilon at strictly lower cost). Shapley values for the
deadweight and core-excess oracles come from the Q20 bench's
verified dividend implementation, imported from
bench_attribution_dag.
"""

from __future__ import annotations

import time
from typing import Any

from bench_attribution_dag import Shape, dividends_form1, shapley_from_dividends
from common import BASE_SEED, draw, provenance, write_results
from harsanyi import AgentNode, AttributionEngine, CoalitionObservation

TOLERANCE = 1e-9
TIE_EPS = 1e-12
TARGETS = {"chain10": 4, "grid3x3": 4, "parallel4x5": 10, "antichain10": 3}


def make_shapes() -> list[Shape]:
    chain = Shape("chain10", [[i - 1] if i else [] for i in range(10)], 11)
    grid_deps: list[list[int]] = []
    for r in range(3):
        for c in range(3):
            d = []
            if r:
                d.append((r - 1) * 3 + c)
            if c:
                d.append(r * 3 + c - 1)
            grid_deps.append(d)
    grid = Shape("grid3x3", grid_deps, 20)
    par_deps = []
    for ch in range(4):
        for k in range(5):
            par_deps.append([ch * 5 + k - 1] if k else [])
    par = Shape("parallel4x5", par_deps, 1296)
    anti = Shape("antichain10", [[] for _ in range(10)], 1024)
    return [chain, grid, par, anti]


def cost_regimes(shape: Shape) -> dict[str, list[float]]:
    full = shape.value((1 << shape.n) - 1)
    targeted = [0.0] * shape.n
    targeted[TARGETS[shape.name]] = 3.0 * full
    return {
        "uniform_low": [0.10 * a for a in shape.weights],
        "targeted": targeted,
        "mixed": [
            shape.weights[i] * (0.2 + 1.3 * draw(BASE_SEED, 0, 9000 + i))
            for i in range(shape.n)
        ],
    }


def members(shape: Shape, mask: int) -> list[str]:
    return [shape.ids[i] for i in range(shape.n) if (mask >> i) & 1]


def oracle_cell(shape: Shape, ideals: list[int], costs: list[float], phi: dict[str, float]) -> dict[str, Any]:
    def cost_of(mask: int) -> float:
        return sum(costs[i] for i in range(shape.n) if (mask >> i) & 1)

    best_mask = 0
    best_net = shape.value(0) - 0.0
    best_cost = 0.0
    for mask in ideals:
        net = shape.value(mask) - cost_of(mask)
        c = cost_of(mask)
        if net > best_net + TIE_EPS or (abs(net - best_net) <= TIE_EPS and c < best_cost - TIE_EPS):
            best_mask, best_net, best_cost = mask, net, c
    tied = [
        m
        for m in ideals
        if m != best_mask
        and abs((shape.value(m) - cost_of(m)) - best_net) <= TIE_EPS
        and abs(cost_of(m) - best_cost) <= TIE_EPS
    ]
    full_mask = (1 << shape.n) - 1
    deadweight = [
        shape.ids[i]
        for i in range(shape.n)
        if phi[shape.ids[i]] - costs[i] < -TIE_EPS
    ]
    excess = float("-inf")
    for mask in ideals:
        if mask == 0 or mask == full_mask:
            continue
        phi_sum = sum(phi[shape.ids[i]] for i in range(shape.n) if (mask >> i) & 1)
        excess = max(excess, (shape.value(mask) - shape.value(0)) - phi_sum)
    if excess == float("-inf"):
        excess = 0.0
    return {
        "optimal": set(members(shape, best_mask)),
        "optimal_net": best_net,
        "tied_alternatives": [members(shape, m) for m in tied],
        "deadweight": deadweight,
        "core_excess": excess,
        "full_net": shape.value(full_mask) - cost_of(full_mask),
    }


def run_cell(shape: Shape, ideals: list[int], costs: list[float], phi: dict[str, float]) -> dict[str, Any]:
    nodes = [
        AgentNode(shape.ids[i], costs[i], [shape.ids[j] for j in shape.deps[i]])
        for i in range(shape.n)
    ]
    engine = AttributionEngine(nodes)
    obs = [CoalitionObservation(members(shape, m), shape.value(m)) for m in ideals]
    started = time.perf_counter()
    report = engine.attribute_and_prune(obs)
    runtime = time.perf_counter() - started
    oracle = oracle_cell(shape, ideals, costs, phi)
    engine_optimal = set(report.optimal_coalition)
    engine_pruned = set(report.pruned_ids)
    expected_pruned = set(shape.ids) - oracle["optimal"]
    checks = {
        "optimal_set_equal": engine_optimal == oracle["optimal"],
        "pruned_set_equal": engine_pruned == expected_pruned,
        "optimal_net_abs_diff": abs(report.optimal_net_welfare - oracle["optimal_net"]),
        "full_net_abs_diff": abs(report.full_net_welfare - oracle["full_net"]),
        "deadweight_equal": list(report.marginal_deadweight_ids) == oracle["deadweight"],
        "core_excess_abs_diff": abs(report.max_core_excess - oracle["core_excess"]),
    }
    return {
        "checks": checks,
        "engine_optimal": sorted(engine_optimal),
        "oracle_optimal": sorted(oracle["optimal"]),
        "oracle_tied_alternatives": oracle["tied_alternatives"],
        "engine_deadweight": list(report.marginal_deadweight_ids),
        "oracle_deadweight": oracle["deadweight"],
        "runtime_s": runtime,
    }


def main() -> None:
    shapes = make_shapes()
    cells: list[dict[str, Any]] = []
    failures: list[str] = []

    for shape in shapes:
        ideals = shape.ideals()
        assert len(ideals) == shape.expected_ideals
        phi = shapley_from_dividends(shape, dividends_form1(shape, ideals))
        for regime, costs in cost_regimes(shape).items():
            cell = run_cell(shape, ideals, costs, phi)
            cell.update({"shape": shape.name, "regime": regime})
            cells.append(cell)
            ok = (
                cell["checks"]["optimal_set_equal"]
                and cell["checks"]["pruned_set_equal"]
                and cell["checks"]["deadweight_equal"]
                and cell["checks"]["optimal_net_abs_diff"] <= TOLERANCE
                and cell["checks"]["full_net_abs_diff"] <= TOLERANCE
                and cell["checks"]["core_excess_abs_diff"] <= TOLERANCE
                and not cell["oracle_tied_alternatives"]
            )
            if regime == "uniform_low" and len(cell["engine_optimal"]) != shape.n:
                failures.append(f"uniform_low pruned on {shape.name}")
            elif not ok:
                failures.append(f"{shape.name}/{regime} disagrees")
            print(f"{shape.name}/{regime}: optimal {len(cell['engine_optimal'])}/{shape.n} ok={ok}")

    # Threshold cell on the chain.
    chain = shapes[0]
    ideals = chain.ideals()
    phi = shapley_from_dividends(chain, dividends_form1(chain, ideals))
    last = chain.ids[-1]
    threshold: dict[str, Any] = {"node": last, "oracle_shapley": phi[last], "runs": {}}
    for label, factor in (("at_value", 1.0), ("above_value", 1.01)):
        costs = [0.0] * chain.n
        costs[-1] = factor * phi[last]
        cell = run_cell(chain, ideals, costs, phi)
        threshold["runs"][label] = {
            "cost": costs[-1],
            "engine_deadweight": cell["engine_deadweight"],
            "node_in_deadweight": last in cell["engine_deadweight"],
        }
        print(f"threshold {label}: deadweight={cell['engine_deadweight']}")
    threshold_ok = (
        not threshold["runs"]["at_value"]["node_in_deadweight"]
        and threshold["runs"]["above_value"]["node_in_deadweight"]
    )
    if not threshold_ok:
        failures.append("threshold cell boundary behaviour differs")

    if failures:
        headline = "the pruner diverges from its documented rule: " + "; ".join(failures)
    else:
        headline = (
            "the pruner follows its documented rule on the registered "
            "games, including where pruning engages and at the "
            "deadweight threshold"
        )
    payload: dict[str, object] = {
        "question": "Q21 the pruner under costs",
        "scenario": "benchmarks/SCENARIO.md section 23 (Amendment 25)",
        "tolerance": TOLERANCE,
        "cells": cells,
        "threshold_cell": threshold,
        "headline": headline,
        **provenance(),
    }
    path = write_results("attribution_prune.json", payload)
    print(f"headline: {headline}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
