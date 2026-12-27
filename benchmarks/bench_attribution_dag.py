"""Q20 Attribution on precedence DAGs: harsanyi's exact ideal-lattice
path, its ideal cap, and its Owen fallback.

Implements benchmarks/SCENARIO.md section 22 as corrected by
Amendment 24. Run:
    python benchmarks/bench_attribution_dag.py
Writes benchmarks/results/attribution_dag.json.

The oracle is the dividend Shapley value the package documents
(Harsanyi dividends by Mobius inversion over the ideal lattice,
each dividend split equally among the ideal's members), computed
bench-side in two cross-checking forms. Form 1 sweeps the ideals
in increasing size, netting each ideal's proper subideals through
inclusion-exclusion over its maximal elements (Boolean SOS on
antichains, where the ideal lattice is the Boolean lattice).
Form 2 is a memoized recursion over coalition masks computing the
same dividends by direct subideal enumeration; it runs on every
shape whose subideal pair count is tractable and is recorded per
shape. The reconstruction identities (dividends rebuild every
ideal's value; the values sum to v(full)) are checked on every
shape.
"""

from __future__ import annotations

import itertools
import time
from functools import lru_cache
from typing import Any

from common import BASE_SEED, draw, provenance, write_results
from harsanyi import AgentNode, AttributionEngine, CoalitionObservation

TOLERANCE = 1e-9
FORM2_PAIR_LIMIT = 50_000_000


class Shape:
    def __init__(self, name: str, deps: list[list[int]], expected_ideals: int) -> None:
        self.name = name
        self.deps = deps
        self.n = len(deps)
        self.expected_ideals = expected_ideals
        self.ids = [f"n{i}" for i in range(self.n)]
        self.weights = [0.2 + draw(BASE_SEED, 0, 10 + i) for i in range(self.n)]
        self.ancestors: list[int] = []
        for i in range(self.n):
            mask = 0
            stack = list(deps[i])
            while stack:
                j = stack.pop()
                if not (mask >> j) & 1:
                    mask |= 1 << j
                    stack.extend(deps[j])
            self.ancestors.append(mask)

    def value(self, mask: int) -> float:
        total = 0.0
        m = mask
        while m:
            bit = m & -m
            total += self.weights[bit.bit_length() - 1]
            m ^= bit
        result: float = total**1.1
        return result

    def closure(self, mask: int) -> int:
        out = mask
        m = mask
        while m:
            bit = m & -m
            out |= self.ancestors[bit.bit_length() - 1]
            m ^= bit
        return out

    def ideals(self) -> list[int]:
        """All order ideals as masks, by recursion over a topological
        node order (nodes are already topologically ordered)."""
        found: list[int] = []
        deps_mask = self.ancestors

        def rec(i: int, current: int) -> None:
            if i == self.n:
                found.append(current)
                return
            rec(i + 1, current)
            if deps_mask[i] & ~current == 0:
                rec(i + 1, current | (1 << i))

        rec(0, 0)
        return found


def make_shapes() -> list[Shape]:
    chain10 = Shape("chain10", [[i - 1] if i else [] for i in range(10)], 11)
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

    def parallel(chains: int, length: int, ideals: int) -> Shape:
        deps = []
        for ch in range(chains):
            for k in range(length):
                deps.append([ch * length + k - 1] if k else [])
        return Shape(f"parallel{chains}x{length}", deps, ideals)

    return [
        chain10,
        grid,
        parallel(4, 5, 1296),
        parallel(5, 6, 16807),
        parallel(6, 6, 117649),
        Shape("antichain15", [[] for _ in range(15)], 32768),
        Shape("antichain16", [[] for _ in range(16)], 65536),
    ]


def maximal_elements(shape: Shape, mask: int) -> list[int]:
    out = []
    m = mask
    while m:
        bit = m & -m
        i = bit.bit_length() - 1
        m ^= bit
        # i is maximal if no other member of mask depends on i
        has_child = False
        mm = mask
        while mm:
            b2 = mm & -mm
            j = b2.bit_length() - 1
            mm ^= b2
            if j != i and (shape.ancestors[j] >> i) & 1:
                has_child = True
                break
        if not has_child:
            out.append(i)
    return out


def dividends_form1(shape: Shape, ideals: list[int]) -> dict[int, float]:
    """Sweep in increasing popcount. d(C) = v(C) - sum of d(J) over
    proper subideals J, the sum netted by inclusion-exclusion over
    C's maximal elements against memoized subideal-sum S, with
    S(C) = v(C) by the zeta identity once d is known below C."""
    by_size = sorted(ideals, key=lambda m: bin(m).count("1"))
    is_antichain = all(d == [] for d in shape.deps)
    divs: dict[int, float] = {}
    sub_sum: dict[int, float] = {0: 0.0}  # S(C) = sum of d(J), J proper subideal of C

    if is_antichain:
        vals = {m: shape.value(m) for m in ideals}
        d = dict(vals)
        for i in range(shape.n):
            bit = 1 << i
            for m in ideals:
                if m & bit:
                    d[m] -= d[m ^ bit]
        return d

    for mask in by_size:
        if mask == 0:
            divs[0] = shape.value(0)
            continue
        maxs = maximal_elements(shape, mask)
        proper = 0.0
        for r in range(1, len(maxs) + 1):
            for combo in itertools.combinations(maxs, r):
                reduced = mask
                for i in combo:
                    reduced ^= 1 << i
                term = sub_sum[reduced] + divs[reduced]
                proper += term if r % 2 == 1 else -term
        divs[mask] = shape.value(mask) - proper
        sub_sum[mask] = proper
    return divs


def dividends_form2(shape: Shape, ideals: list[int]) -> dict[int, float]:
    """Memoized recursion over masks: d(C) = v(C) - sum of d(J) over
    all proper subideals, enumerated directly."""
    ideal_set = set(ideals)

    @lru_cache(maxsize=None)
    def d(mask: int) -> float:
        total = shape.value(mask)
        sub = (mask - 1) & mask
        while sub:
            if sub in ideal_set:
                total -= d(sub)
            sub = (sub - 1) & mask
        return total

    return {m: d(m) for m in ideals}


def reconstruction_max_error(shape: Shape, ideals: list[int], divs: dict[int, float]) -> float:
    """Max |Z(C) - v(C)| over ideals, where Z(C) sums the dividends
    over C's subideals. Independent of the form 1 sweep's own
    bookkeeping: antichains sum submasks directly (pair counts at
    most 3^16, paid once); other shapes use a memoized zeta
    recursion netting proper subideals by inclusion-exclusion over
    maximal elements."""
    if all(d == [] for d in shape.deps):
        worst = 0.0
        ideal_set = set(ideals)
        for mask in ideals:
            rebuilt = 0.0
            sub = mask
            while True:
                if sub in ideal_set:
                    rebuilt += divs[sub]
                if sub == 0:
                    break
                sub = (sub - 1) & mask
            worst = max(worst, abs(rebuilt - shape.value(mask)))
        return worst

    @lru_cache(maxsize=None)
    def zeta(mask: int) -> float:
        if mask == 0:
            return divs[0]
        maxs = maximal_elements(shape, mask)
        proper = 0.0
        for r in range(1, len(maxs) + 1):
            for combo in itertools.combinations(maxs, r):
                reduced = mask
                for i in combo:
                    reduced ^= 1 << i
                proper += zeta(reduced) if r % 2 == 1 else -zeta(reduced)
        return divs[mask] + proper

    return max(abs(zeta(m) - shape.value(m)) for m in ideals)


def shapley_from_dividends(shape: Shape, divs: dict[int, float]) -> dict[str, float]:
    phi = [0.0] * shape.n
    for mask, dv in divs.items():
        if mask == 0 or dv == 0.0:
            continue
        card = bin(mask).count("1")
        share = dv / card
        m = mask
        while m:
            bit = m & -m
            phi[bit.bit_length() - 1] += share
            m ^= bit
    return {shape.ids[i]: phi[i] for i in range(shape.n)}


def members(shape: Shape, mask: int) -> list[str]:
    return [shape.ids[i] for i in range(shape.n) if (mask >> i) & 1]


def engine_for(shape: Shape, cap: int | None) -> AttributionEngine:
    nodes = [
        AgentNode(shape.ids[i], 0.0, [shape.ids[j] for j in shape.deps[i]])
        for i in range(shape.n)
    ]
    if cap is None:
        return AttributionEngine(nodes)
    return AttributionEngine.with_max_ideals(nodes, cap)


def exact_cell(shape: Shape, ideals: list[int], oracle: dict[str, float], cap: int | None, label: str) -> dict[str, Any]:
    cell: dict[str, Any] = {"cap": cap, "label": label}
    engine = engine_for(shape, cap)
    obs = [CoalitionObservation(members(shape, m), shape.value(m)) for m in ideals]
    started = time.perf_counter()
    try:
        report = engine.attribute_and_prune(obs)
    except (ValueError, RuntimeError) as exc:
        cell["status"] = "refused"
        cell["error"] = str(exc)
        cell["runtime_s"] = time.perf_counter() - started
        return cell
    cell["runtime_s"] = time.perf_counter() - started
    cell["status"] = "ran"
    engine_values = report.shapley_values
    cell["max_abs_diff_vs_oracle"] = max(
        abs(engine_values[pid] - oracle[pid]) for pid in shape.ids
    )
    cell["pruned_ids"] = report.pruned_ids
    return cell


def main() -> None:
    shapes = make_shapes()
    shape_results: list[dict[str, Any]] = []
    disagreements: list[str] = []
    cap_discrepancies: list[str] = []

    for shape in shapes:
        ideals = shape.ideals()
        entry: dict[str, Any] = {
            "shape": shape.name,
            "nodes": shape.n,
            "registered_ideals": shape.expected_ideals,
            "enumerated_ideals": len(ideals),
        }
        assert len(ideals) == shape.expected_ideals, (shape.name, len(ideals))

        divs1 = dividends_form1(shape, ideals)
        # Reconstruction identity for form 1, computed by an
        # independent zeta pass: Z(C) = sum of d(J) over subideals
        # J of C must rebuild v(C) on every ideal.
        recon_max = reconstruction_max_error(shape, ideals, divs1)
        phi1 = shapley_from_dividends(shape, divs1)
        entry["oracle_form1"] = {
            "reconstruction_max_error": recon_max,
            "efficiency_error": abs(sum(phi1.values()) - shape.value((1 << shape.n) - 1)),
        }

        # Form 2 where the subideal pair count is tractable.
        pair_count = sum(2 ** bin(m).count("1") for m in ideals)
        if pair_count <= FORM2_PAIR_LIMIT:
            divs2 = dividends_form2(shape, ideals)
            phi2 = shapley_from_dividends(shape, divs2)
            entry["oracle_form2_max_abs_diff"] = max(
                abs(phi1[p] - phi2[p]) for p in shape.ids
            )
            if entry["oracle_form2_max_abs_diff"] > TOLERANCE:
                disagreements.append(f"oracle forms disagree on {shape.name}")
        else:
            entry["oracle_form2_max_abs_diff"] = None
            entry["oracle_form2_note"] = (
                f"subideal pair count {pair_count} above the registered "
                "tractability limit; form 1 stands with its reconstruction "
                "identities on this shape"
            )

        engine = engine_for(shape, None)
        entry["count_ideals_up_to"] = engine.count_ideals_up_to(10**9)
        if entry["count_ideals_up_to"] != shape.expected_ideals:
            cap_discrepancies.append(f"count mismatch on {shape.name}")

        if len(ideals) <= 50_000:
            entry["exact_default_cap"] = exact_cell(shape, ideals, phi1, None, "default")
        else:
            entry["exact_default_cap"] = exact_cell(shape, ideals, phi1, None, "default")
            if entry["exact_default_cap"]["status"] != "refused":
                cap_discrepancies.append(
                    f"{shape.name} ran at the default cap above 50000 ideals"
                )
            entry["exact_raised_cap"] = exact_cell(shape, ideals, phi1, 200_000, "raised")
        for key in ("exact_default_cap", "exact_raised_cap"):
            cell = entry.get(key)
            if cell and cell.get("status") == "ran" and cell["max_abs_diff_vs_oracle"] > TOLERANCE:
                disagreements.append(
                    f"engine diverges from oracle on {shape.name} ({key}): "
                    f"{cell['max_abs_diff_vs_oracle']}"
                )
        entry["oracle_values"] = phi1
        shape_results.append(entry)
        print(f"{shape.name}: ideals {len(ideals)}, cells done")

    # Fallback cell: parallel4x5 forced below its ideal count.
    fb_shape = next(s for s in shapes if s.name == "parallel4x5")
    fb_ideals = fb_shape.ideals()
    fb_oracle = shapley_from_dividends(fb_shape, dividends_form1(fb_shape, fb_ideals))
    fb_engine = engine_for(fb_shape, 100)

    def value_fn(member_ids: list[str]) -> float:
        mask = 0
        for pid in member_ids:
            mask |= 1 << int(pid[1:])
        return fb_shape.value(fb_shape.closure(mask))

    fallback: dict[str, Any] = {"shape": "parallel4x5", "forced_cap": 100, "settings": {}}
    for label, strata, samples in (("defaults", 25, 40), ("larger", 50, 200)):
        rep = fb_engine.estimate_shapley_owen(
            value_fn, strata=strata, samples_per_stratum=samples, seed=BASE_SEED
        )
        est = rep.shapley_estimates
        mse = sum((est[p] - fb_oracle[p]) ** 2 for p in fb_shape.ids) / fb_shape.n
        covered = sum(
            1
            for p in fb_shape.ids
            if rep.ci95_lower[p] <= fb_oracle[p] <= rep.ci95_upper[p]
        )
        fallback["settings"][label] = {
            "strata": strata,
            "samples_per_stratum": samples,
            "mse_vs_oracle": mse,
            "oracle_evaluations": rep.oracle_evaluations,
            "ci95_coverage": f"{covered}/{fb_shape.n}",
            "mean_standard_error": sum(rep.standard_errors.values()) / fb_shape.n,
        }
        print(f"fallback {label}: mse {mse:.3e}, coverage {covered}/{fb_shape.n}")

    if disagreements:
        headline = "divergence: " + "; ".join(disagreements)
    elif cap_discrepancies:
        headline = "cap discrepancy: " + "; ".join(cap_discrepancies)
    else:
        headline = (
            "precedence attribution is exact where the package claims "
            "exactness, at ideal counts up to the largest admitted shape"
        )

    payload: dict[str, object] = {
        "question": "Q20 attribution on precedence DAGs",
        "scenario": "benchmarks/SCENARIO.md section 22 (Amendments 23 and 24)",
        "tolerance": TOLERANCE,
        "shapes": shape_results,
        "fallback": fallback,
        "headline": headline,
        **provenance(),
    }
    path = write_results("attribution_dag.json", payload)
    print(f"headline: {headline}")
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
