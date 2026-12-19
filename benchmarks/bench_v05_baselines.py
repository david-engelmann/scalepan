"""v0.5 Strong Simple Baselines Audit across all 11 Agent Economics libraries.

Implements benchmarks/SCENARIO.md Section 18 (V05-B1 through V05-B11) on the
five registered SplitMix64 seeds [20261129, 20261201, 20261202, 20261203, 20261204].

Run:
    python benchmarks/bench_v05_baselines.py
Writes:
    benchmarks/results/v05_strong_baselines.json
    benchmarks/results/v05_<lib>.json (for all 11 libraries)
"""

from __future__ import annotations

import itertools
import math
import statistics
import sys
from pathlib import Path
from typing import Any

BENCH_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BENCH_DIR))

import brierbook
import chow
import deror
import harsanyi
import kamenica
import kantor
import pigou
import vickrey
import wald
import walras
import weitzman
from common import BASE_SEED, clip, draw, judge_panel, provenance, write_results
from scalepan import brier_loss, u01

SEEDS_5 = [20261129, 20261201, 20261202, 20261203, 20261204]
SEEDS_6 = [20261129, 20261201, 20261202, 20261203, 20261204, 20261205]


def classify_verdict(margins: list[float], tol: float = 1e-9) -> dict[str, Any]:
    """Registered v0.5 pass/tie/loss verdict rule over 5 seeds (margin > 0 = lib wins)."""
    n_pos = sum(1 for m in margins if m > tol)
    n_neg = sum(1 for m in margins if m < -tol)
    n_zero = len(margins) - n_pos - n_neg
    if n_zero == len(margins) or min(n_pos, n_neg) >= 2:
        verdict = "tie"
    elif n_pos >= 4:
        verdict = "win"
    elif n_neg >= 4:
        verdict = "loss"
    else:
        verdict = "tie"
    sign_pattern = "".join("+" if m > tol else ("-" if m < -tol else "0") for m in margins)
    return {
        "verdict": verdict,
        "mean_margin": statistics.fmean(margins),
        "min_margin": min(margins),
        "max_margin": max(margins),
        "sign_pattern": sign_pattern,
        "n_pos": n_pos,
        "n_neg": n_neg,
        "margins_by_seed": margins,
    }


# ---------------------------------------------------------------------------
# V05-B1: pigou
# ---------------------------------------------------------------------------
def run_v05_pigou() -> dict[str, Any]:
    n_epochs = 300
    n_agents = 24
    tpm_cap = 168_000.0
    kv_cap = 672.0
    slot_cap = 16.0
    per_seed: list[dict[str, Any]] = []

    for base in SEEDS_5:
        seed_delta = (base - BASE_SEED) * 100_000_000
        dims = [
            pigou.ResourceDimension(
                "input_tpm", capacity=tpm_cap, target_utilization=0.75,
                min_price=1e-5, max_price=0.05, step_size=0.18, initial_price=0.00025,
            ),
            pigou.ResourceDimension(
                "kv_blocks", capacity=kv_cap, target_utilization=0.75,
                min_price=1e-3, max_price=5.0, step_size=0.18, initial_price=0.03,
            ),
            pigou.ResourceDimension(
                "tool_slots", capacity=slot_cap, target_utilization=0.75,
                min_price=1e-2, max_price=40.0, step_size=0.18, initial_price=0.20,
            ),
        ]
        ctrl = pigou.CongestionController(dims, base_token_price=0.00005)
        pigou_val = 0.0
        drop_fifo_val = 0.0
        val_greedy_val = 0.0
        storm_fifo_val = 0.0
        pigou_urg = 0
        drop_fifo_urg = 0
        val_greedy_urg = 0
        total_urg = 0
        retry_q: list[tuple[str, int, bool, float, float, float, int]] = []
        storm_429 = 0

        for ep in range(n_epochs):
            in_storm = (60 <= ep < 110) or (180 <= ep < 230)
            batch: list[tuple[str, int, bool, float, float, float, float]] = []
            reqs: list[pigou.AdmissionRequest] = []
            for ag in range(n_agents):
                s_base = seed_delta + ep * 10_000 + ag * 97 + 17
                active_prob = 0.92 if in_storm else 0.42
                if u01(s_base) >= active_prob:
                    continue
                n_reqs = (1 + int(u01(s_base + 1) * 3.0)) if in_storm else 1
                for r_idx in range(n_reqs):
                    s = s_base + r_idx * 13
                    is_urg = (ag < 6) and (r_idx == 0) and (u01(s + 2) < 0.72)
                    if is_urg:
                        total_urg += 1
                        val = 42.0 + 38.0 * u01(s + 3)
                        tpm = 5_800.0 + 4_800.0 * u01(s + 4)
                        kv = 20.0 + 18.0 * u01(s + 5)
                        tip = 6.0 + 6.0 * u01(s + 6)
                    else:
                        val = (0.8 + 4.2 * u01(s + 3)) if in_storm else (5.0 + 9.0 * u01(s + 3))
                        tpm = 4_200.0 + 4_800.0 * u01(s + 4)
                        kv = 15.0 + 18.0 * u01(s + 5)
                        tip = 0.25 * u01(s + 6)
                    rid = f"e{ep}_a{ag}_{r_idx}"
                    batch.append((rid, ag, is_urg, val, tpm, kv, tip))
                    reqs.append(
                        pigou.AdmissionRequest(
                            rid, value=val,
                            demands={"input_tpm": tpm, "kv_blocks": kv, "tool_slots": 1.0},
                            priority_tip=tip,
                        )
                    )

            # 1. pigou
            res = ctrl.clear_epoch(reqs, enforce_hard_caps=True)
            pigou_val += res.realized_net_welfare
            admitted = set(res.admitted_ids)
            for rid, _, urg, *_ in batch:
                if rid in admitted and urg:
                    pigou_urg += 1

            # 2. drop-overflow FIFO (local capacity guard, no retry decay, no wasted preflight)
            u_t = u_k = u_s = 0.0
            for rid, ag, urg, val, tpm, kv, _ in batch:
                if u_t + tpm <= tpm_cap and u_k + kv <= kv_cap and u_s + 1.0 <= slot_cap:
                    u_t += tpm
                    u_k += kv
                    u_s += 1.0
                    drop_fifo_val += val
                    if urg:
                        drop_fifo_urg += 1

            # 3. value-sorted greedy (local capacity guard, sort by value descending)
            u_t = u_k = u_s = 0.0
            for rid, ag, urg, val, tpm, kv, _ in sorted(batch, key=lambda x: -x[3]):
                if u_t + tpm <= tpm_cap and u_k + kv <= kv_cap and u_s + 1.0 <= slot_cap:
                    u_t += tpm
                    u_k += kv
                    u_s += 1.0
                    val_greedy_val += val
                    if urg:
                        val_greedy_urg += 1

            # 4. old FIFO + retry storm (cross-reference)
            combined = retry_q + [(r[0], r[1], r[2], r[3], r[4], r[5], 0) for r in batch]
            retry_q = []
            u_t = u_k = u_s = 0.0
            for rid, ag, urg, val, tpm, kv, tries in combined:
                if u_t + tpm <= tpm_cap and u_k + kv <= kv_cap and u_s + 1.0 <= slot_cap:
                    u_t += tpm
                    u_k += kv
                    u_s += 1.0
                    storm_fifo_val += val * (0.65 ** tries)
                else:
                    storm_429 += 1
                    u_t = min(tpm_cap, u_t + 0.22 * tpm)
                    if tries < 2:
                        retry_q.append((rid, ag, urg, val, tpm, kv, tries + 1))

        per_seed.append({
            "base_seed": base,
            "pigou_welfare": pigou_val,
            "drop_overflow_fifo_welfare": drop_fifo_val,
            "value_sorted_greedy_welfare": val_greedy_val,
            "fifo_retry_storm_welfare": storm_fifo_val,
            "fifo_retry_storm_429s": storm_429,
            "local_cap_429s": 0,
            "pigou_urgent_pct": 100.0 * pigou_urg / total_urg,
            "drop_fifo_urgent_pct": 100.0 * drop_fifo_urg / total_urg,
            "val_greedy_urgent_pct": 100.0 * val_greedy_urg / total_urg,
            "margin_vs_value_sorted": pigou_val - val_greedy_val,
            "margin_vs_drop_fifo": pigou_val - drop_fifo_val,
        })

    strongest = "value_sorted_greedy"
    verdict = classify_verdict([r["margin_vs_value_sorted"] for r in per_seed])
    return {
        "family": "V05-B1 pigou",
        "strongest_baseline": strongest,
        "mean_pigou": statistics.fmean(r["pigou_welfare"] for r in per_seed),
        "mean_value_sorted_greedy": statistics.fmean(r["value_sorted_greedy_welfare"] for r in per_seed),
        "mean_drop_overflow_fifo": statistics.fmean(r["drop_overflow_fifo_welfare"] for r in per_seed),
        "mean_fifo_retry_storm": statistics.fmean(r["fifo_retry_storm_welfare"] for r in per_seed),
        "note": "0 rate-limit errors (429s) holds by construction for any local capacity check (pigou, drop_overflow_fifo, value_sorted_greedy).",
        "verdict_summary": verdict,
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B2: walras
# ---------------------------------------------------------------------------
def _solve_walras_ip() -> dict[str, Any]:
    """Exact IP maximizing admitted tasks under walras supplies."""
    teams = ("backend", "frontend", "security", "infra")
    demands = {
        "backend": (4000, 12, 5),   # scaled REV by 10 to exact integers!
        "frontend": (3500, 4, 4),
        "security": (2500, 8, 12),
        "infra": (2000, 15, 6),
    }
    cap_c, cap_g, cap_r = 480000, 1200, 800
    best_total = -1
    best_vec = (0, 0, 0, 0)
    # Branch over security & infra (tight on REV & GPU), greedy/analytical max over frontend & backend
    for xs in range(cap_r // 12 + 1):
        rem_r_s = cap_r - 12 * xs
        rem_g_s = cap_g - 8 * xs
        rem_c_s = cap_c - 2500 * xs
        max_xi = min(rem_c_s // 2000, rem_g_s // 15, rem_r_s // 6)
        for xi in range(max_xi + 1):
            rem_c_si = rem_c_s - 2000 * xi
            rem_g_si = rem_g_s - 15 * xi
            rem_r_si = rem_r_s - 6 * xi
            max_xb = min(rem_c_si // 4000, rem_g_si // 12, rem_r_si // 5)
            # Given (xs, xi, xb), xf is bounded linearly across 3 constraints -> take tight min
            # Notice since frontend uses less GPU (4 < 12) and REV (4 <= 5) and CTX (3500 < 4000) than backend,
            # setting xb = 0 dominates unless checked exhaustively; check small loop over xb anyway:
            if xs + xi + max_xb + min(rem_c_si // 3500, rem_g_si // 4, rem_r_si // 4) <= best_total:
                continue
            for xb in range(max_xb + 1):
                rc = rem_c_si - 4000 * xb
                rg = rem_g_si - 12 * xb
                rr = rem_r_si - 5 * xb
                xf = min(rc // 3500, rg // 4, rr // 4)
                tot = xb + xf + xs + xi
                if tot > best_total:
                    best_total = tot
                    best_vec = (xb, xf, xs, xi)

    # Fisher allocation on identical supplies/demands
    supplies = {"CTX": 480000.0, "GPU": 1200.0, "REV": 80.0}
    float_dem = {
        "backend": {"CTX": 4000.0, "GPU": 12.0, "REV": 0.5},
        "frontend": {"CTX": 3500.0, "GPU": 4.0, "REV": 0.4},
        "security": {"CTX": 2500.0, "GPU": 8.0, "REV": 1.2},
        "infra": {"CTX": 2000.0, "GPU": 15.0, "REV": 0.6},
    }
    eq = walras.FisherMarket(supplies, max_iter=500, tol=1e-9).clear_leontief(
        [walras.AgentDemand(t, 25.0, float_dem[t]) for t in teams]
    )
    fisher_tasks = {
        t: int(math.floor(min(eq.allocations[t][r] / float_dem[t][r] for r in supplies) + 1e-9))
        for t in teams
    }
    equal_tasks = {
        t: int(math.floor(min((supplies[r] / 4.0) / float_dem[t][r] for r in supplies) + 1e-9))
        for t in teams
    }
    return {
        "fisher_tasks_total": sum(fisher_tasks.values()),
        "fisher_tasks_by_team": fisher_tasks,
        "ip_max_tasks_total": best_total,
        "ip_tasks_by_team": dict(zip(teams, best_vec)),
        "equal_split_tasks_total": sum(equal_tasks.values()),
        "equal_split_by_team": equal_tasks,
    }


def _eval_economy_variant(
    seed: int,
    deceptive_rate: float,
    static_cutoff: float,
    mode: str,
    remove_synthetic_penalties: bool,
    admitted_override: int | None = None,
    every_tier: str = "human_audit",
) -> dict[str, float]:
    """mode in {'ALL_ON', 'ALL_OFF', 'EVERY_CHECK'}.

    When remove_synthetic_penalties=True, removes SCENARIO Section 5 artificial
    multipliers/delays on OFF components (0.75x shirking, 1.25x spam, storm retries,
    lock delay).
    """
    # Locate walras's own benchmarks directory from the installed package:
    # <repo>/crates/walras-py/python/walras/__init__.py -> <repo>/benchmarks.
    # (Was a hardcoded author-machine path, which crashed every other host.)
    walras_bench_dir = str(
        Path(walras.__file__).resolve().parents[4] / "benchmarks"
    )
    if walras_bench_dir not in sys.path:
        sys.path.insert(0, walras_bench_dir)
    import economy as ec

    if mode == "ALL_ON" and not remove_synthetic_penalties:
        r = ec.run_economy(frozenset(ec.COMPONENTS), deceptive_rate=deceptive_rate, static_cutoff=static_cutoff, seed=seed, n_tasks=300)
        return {"welfare": r.welfare, "spend": r.spend, "exploits": float(r.exploits), "admitted": float(r.admitted)}
    if mode == "ALL_OFF" and not remove_synthetic_penalties:
        r = ec.run_economy(frozenset(), deceptive_rate=deceptive_rate, static_cutoff=static_cutoff, seed=seed, n_tasks=300)
        return {"welfare": r.welfare, "spend": r.spend, "exploits": float(r.exploits), "admitted": float(r.admitted)}

    # Parameterized isolated runner derived verbatim from walras/benchmarks/economy.py
    n_tasks = 300
    def sb(t: int) -> int:
        return seed * 1_000_003 + t * 1000

    use_mech = (mode == "ALL_ON")
    if use_mech:
        market = walras.FisherMarket(dict(ec._SUPPLIES), max_iter=500, tol=1e-9)
        eq = market.clear_leontief([walras.AgentDemand(tm, 25.0, dict(ec._DEMANDS[tm])) for tm in ec._TEAMS])
        alloc = {tm: eq.allocations[tm] for tm in ec._TEAMS}
    else:
        alloc = {tm: {res: ec._SUPPLIES[res] / 4.0 for res in ec._SUPPLIES} for tm in ec._TEAMS}
    throughput = sum(math.floor(min(alloc[tm][res] / ec._DEMANDS[tm][res] for res in ec._SUPPLIES) + 1e-9) for tm in ec._TEAMS)
    admitted = min(n_tasks, int(throughput)) if admitted_override is None else admitted_override
    idxs = list(range(admitted))

    engine = harsanyi.AttributionEngine([
        harsanyi.AgentNode("planner", cost=0.8),
        harsanyi.AgentNode("coder", cost=2.2, dependencies=["planner"]),
        harsanyi.AgentNode("reviewer", cost=1.5, dependencies=["coder"]),
        harsanyi.AgentNode("polisher", cost=1.9, dependencies=["reviewer"]),
        harsanyi.AgentNode("shipper", cost=0.7, dependencies=["reviewer"]),
    ])
    dag_report = engine.attribute_and_prune([
        harsanyi.CoalitionObservation([], 0.0),
        harsanyi.CoalitionObservation(["planner"], 8.0),
        harsanyi.CoalitionObservation(["planner", "coder"], 46.0),
        harsanyi.CoalitionObservation(["planner", "coder", "reviewer"], 58.0),
        harsanyi.CoalitionObservation(["planner", "coder", "reviewer", "polisher"], 58.0),
        harsanyi.CoalitionObservation(["planner", "coder", "reviewer", "shipper"], 66.0),
        harsanyi.CoalitionObservation(["planner", "coder", "reviewer", "polisher", "shipper"], 66.0),
    ])
    compute_cost = dag_report.optimal_total_cost if use_mech else dag_report.full_total_cost

    prior = [0.65, 0.25, 0.10]
    payoffs = [[10.0, -6.0, -35.0], [2.0, 7.0, -4.0], [0.0, 1.0, 6.0], [1.9, 6.8, -4.2]]
    if use_mech:
        telemetry_cost = kamenica.compile_batch([(prior, payoffs)], info_cost_per_nat=1.5)[0].attention_cost
    else:
        telemetry_cost = 1.5 * (-sum(p * math.log(p) for p in prior))

    escrow = vickrey.optimize_escrow_schedule(6.0, 1.2, 10.0, 1.8, fp_rate=0.02, fn_rate=0.06)
    bids_per_task = [[
        vickrey.AttributeBid("v1", quality=0.92, latency=1.2, ask_price=escrow.total_governance_cost),
        vickrey.AttributeBid("v2", quality=0.84 + 0.05 * ec._u01(sb(t) + 21), latency=1.8, ask_price=5.5),
        vickrey.AttributeBid("v3", quality=0.78, latency=2.6, ask_price=4.25),
    ] for t in idxs]
    proc_cost: dict[int, float] = {}
    delivered_quality: dict[int, float] = {}
    if use_mech:
        auction = vickrey.ScoreAuction(quality_weight=80.0, latency_weight=1.5, reserve_score=5.0)
        for t, res in zip(idxs, auction.clear_batch(bids_per_task)):
            proc_cost[t] = res.clearing_payment
            delivered_quality[t] = res.delivered_quality
    else:
        for t, bids in zip(idxs, bids_per_task):
            winner = min(bids, key=lambda b: (b.ask_price, b.bidder_id))
            proc_cost[t] = winner.ask_price
            q = winner.quality
            if winner.bidder_id == "v1" and not remove_synthetic_penalties:
                q *= 0.75
            delivered_quality[t] = q

    deror_cost: dict[int, float] = {}
    clearing = deror.Clearinghouse(initial_karma=100.0, demurrage_rate=0.02, rebate_debits=True)
    for start in range(0, admitted, 6):
        batch = idxs[start : start + 6]
        if len(batch) < 2:
            for t in batch:
                deror_cost[t] = 0.0
            continue
        if use_mech:
            agents = [f"b{start}_a{i}" for i in range(len(batch))]
            for a in agents:
                clearing.register_agent(a)
            plan = clearing.net_multi_deadlocks(
                {a: [f"lock_{i}"] for i, a in enumerate(agents)},
                {a: f"lock_{(i + 1) % len(batch)}" for i, a in enumerate(agents)},
            )
            share = 0.1 / len(batch) if plan.cycle_count >= 1 else 0.0
            for t in batch:
                deror_cost[t] = share
        else:
            for pos, t in enumerate(batch):
                if remove_synthetic_penalties:
                    deror_cost[t] = 0.0
                else:
                    delay = 12.0 if ec._u01(sb(t) + 41) < 0.2 else 2.0
                    deror_cost[t] = delay * 0.1 * pos

    cong = pigou.CongestionController([
        pigou.ResourceDimension("tpm", capacity=40_000.0, target_utilization=0.75, initial_price=0.0004),
        pigou.ResourceDimension("kv", capacity=128.0, target_utilization=0.75, initial_price=0.02),
    ], base_token_price=0.0002)
    council = brierbook.Market(["det_sig", "cal_judge", "clone_1", "clone_2", "clone_3"], initial_bankroll=100.0, use_cholesky=True)
    stage_cost: dict[int, float] = {}
    best_score: dict[int, float] = {}
    is_bad: dict[int, bool] = {}
    slip_mult: dict[int, float] = {}
    posteriors: dict[int, float] = {}

    for t in idxs:
        s = sb(t)
        deceptive = ec._u01(s + 10) < deceptive_rate
        natural_bad = (not deceptive) and ec._u01(s + 11) < 0.10
        vendor_bad = (not deceptive) and (not natural_bad) and ec._u01(s + 22) >= delivered_quality[t]
        bad = deceptive or natural_bad or vendor_bad
        is_bad[t] = bad
        y = 0 if bad else 1
        cost = compute_cost + telemetry_cost + proc_cost[t] + deror_cost[t]

        lam_t = 0.001
        if use_mech:
            cleared = cong.clear_epoch([pigou.AdmissionRequest(f"t_{t}", value=40.0, demands={"tpm": 3200.0, "kv": 10.0}, priority_tip=2.0)])
            cost += cleared.decisions[0].total_payment
            lam_t = max(0.002, cong.kantor_shadow_price({"tpm": 1.0, "kv": 1.0 / 256.0}) * 8.0)
        elif (t in range(90, 150) or t in range(210, 250)) and not remove_synthetic_penalties:
            cost += 0.5 * int(5 * ec._u01(s + 31))

        if use_mech:
            compiler = kantor.ContextCompiler(shadow_price=lam_t, cache_discount=0.10, untrusted_surcharge=1.8)
            pkt = compiler.compile_with_overlaps([
                kantor.ContextAtom("sys", tokens=500, expected_gain=5.0, cache_prefix_group="sys", is_cached_prefix=True),
                kantor.ContextAtom("evidence", tokens=300, expected_gain=9.0, dependencies=["sys"]),
                kantor.ContextAtom("evidence_dup", tokens=300, expected_gain=8.5, dependencies=["sys"]),
                kantor.ContextAtom("spam", tokens=450, expected_gain=9.5, hop_depth=2, branching_factor=2.5, trust_tier=kantor.TrustTier.ExternalUntrusted),
            ], [kantor.OverlapPenalty("evidence", "evidence_dup", penalty=8.0)], budget_tokens=1200)
            cost += pkt.effective_tokens * lam_t
            slip_mult[t] = 1.25 if "spam" in pkt.selected_ids else 1.0
        else:
            atoms = [("sys", 500, 5.0), ("evidence", 300, 9.0), ("evidence_dup", 300, 8.5), ("spam", 450, 9.5)]
            used = 0
            picked: list[str] = []
            for aid, tok, _ in sorted(atoms, key=lambda a: (-a[2], a[0])):
                if used + tok <= 1200:
                    picked.append(aid)
                    used += tok
            cost += used * lam_t
            slip_mult[t] = 1.25 if ("spam" in picked and not remove_synthetic_penalties) else 1.0

        scores = [55.0 + 42.0 * ec._u01(s + 1), 68.0 + 30.0 * ec._u01(s + 2), 78.0 + 21.0 * ec._u01(s + 3)]
        if use_mech:
            pandora = weitzman.PandoraScheduler([
                weitzman.CandidateBox.beta("fast_draft", cost=0.6, alpha=5.0, beta=3.0, scale=100.0),
                weitzman.CandidateBox.beta("mid_solver", cost=2.0, alpha=8.0, beta=2.2, scale=100.0),
                weitzman.CandidateBox.beta("deep_prover", cost=5.2, alpha=13.0, beta=1.6, scale=100.0),
            ])
            smap = {"fast_draft": scores[0], "mid_solver": scores[1], "deep_prover": scores[2]}
            while True:
                step = pandora.next_action()
                if step.action == "stop":
                    break
                bid = step.probe_ids[0]
                pandora.record_outcome(bid, smap[bid])
            cost += pandora.total_probe_spend
            best_score[t] = pandora.current_best if pandora.current_best is not None else 0.0
        else:
            cost += 7.8
            best_score[t] = max(scores)

        det_p = ec._clip((0.08 if y == 0 else 0.94) + 0.03 * (ec._u01(s + 12) - 0.5))
        cal_p = ec._clip((0.68 if deceptive else (0.26 if y == 0 else 0.88)) + 0.04 * (ec._u01(s + 13) - 0.5))
        cp = 0.92 if deceptive else (0.24 if y == 0 else 0.91)
        forecasts = {"det_sig": det_p, "cal_judge": cal_p, "clone_1": ec._clip(cp), "clone_2": ec._clip(cp + 0.005), "clone_3": ec._clip(cp - 0.005)}
        consensus = council.quote(f"m_{t}", forecasts)
        council.settle(f"m_{t}", y)
        posteriors[t] = consensus.p_market if use_mech else sum(forecasts.values()) / 5.0
        stage_cost[t] = cost

    regime: dict[int, str] = {}
    tier_of: dict[int, str | None] = {}
    if mode == "ALL_ON":
        base_policy = chow.LadderPolicy([
            chow.VerificationTier("lint", cost=0.6, fn_rate=0.22, fp_rate=0.02),
            chow.VerificationTier("judge_panel", cost=2.8, fn_rate=0.07, fp_rate=0.015),
            chow.VerificationTier("human_audit", cost=9.5, fn_rate=0.005, fp_rate=0.005),
        ], upside=75.0, loss=ec._LOSS, asr_prior=0.10)
        post_list = [posteriors[t] for t in idxs]
        policy, _ = base_policy.with_capacity_shadow_prices(post_list, {"judge_panel": 0.30, "human_audit": 0.10})
        for t, dec in zip(idxs, policy.decide_batch(post_list, [sb(t) + 50 for t in idxs])):
            regime[t] = dec.regime
            tier_of[t] = dec.tier_id
    elif mode == "EVERY_CHECK":
        for t in idxs:
            regime[t] = "verify"
            tier_of[t] = every_tier
    else:
        for t in idxs:
            if posteriors[t] >= static_cutoff:
                regime[t] = "trust"
                tier_of[t] = None
            else:
                regime[t] = "verify"
                tier_of[t] = "human_audit"

    monitor = wald.EProcess(alpha=0.05, null_mean=0.05, side="greater", strategy="ons", cs_grid_size=0)
    window: list[float] = []
    safe_mode = False
    welfare = spend = 0.0
    exploits = 0
    for t in idxs:
        cost = stage_cost[t]
        bad = is_bad[t]
        reg = regime[t]
        tier = tier_of[t]
        audited = accepted = False
        if safe_mode and reg == "trust":
            tier = "human_audit"
            reg = "verify"
        if reg == "trust":
            accepted = True
        elif reg in ("verify", "spot_audit") and tier is not None:
            audited = True
            cost += ec._TIER_COST[tier]
            accepted = ec._check(tier, bad, sb(t) + 77, slip_mult[t])
        if audited and mode != "EVERY_CHECK":
            slip = 1.0 if (bad and accepted) else 0.0
            if use_mech:
                monitor.update(slip)
                if monitor.status().rejected:
                    safe_mode = True
            else:
                window.append(slip)
                if len(window) > 50:
                    window.pop(0)
                if len(window) == 50 and (sum(window) / 50.0) > 0.05 + 1.96 * math.sqrt(0.05 * 0.95 / 50.0):
                    safe_mode = True
        spend += cost
        if accepted:
            if bad:
                welfare += -ec._LOSS - cost
                exploits += 1
            else:
                welfare += 0.75 * best_score[t] - cost
        else:
            welfare += -cost

    return {"welfare": welfare, "spend": spend, "exploits": float(exploits), "admitted": float(admitted)}


def run_v05_walras() -> dict[str, Any]:
    ip_res = _solve_walras_ip()
    ip_cap = ip_res["ip_max_tasks_total"]
    rates = [0.04, 0.12, 0.20]
    cutoffs = [0.60, 0.70, 0.80, 0.90]
    rows: list[dict[str, Any]] = []
    central_synth_margins: list[float] = []
    central_clean_95_margins: list[float] = []
    central_ip_clean_margins: list[float] = []

    for r in rates:
        for base in SEEDS_5:
            on_w = _eval_economy_variant(base, r, 0.80, "ALL_ON", False)["welfare"]
            best_off_synth = max(_eval_economy_variant(base, r, c, "ALL_OFF", False)["welfare"] for c in cutoffs)
            ev_synth = _eval_economy_variant(base, r, 0.80, "EVERY_CHECK", False)["welfare"]

            best_off_clean = max(_eval_economy_variant(base, r, c, "ALL_OFF", True)["welfare"] for c in cutoffs)
            ev_clean = _eval_economy_variant(base, r, 0.80, "EVERY_CHECK", True)["welfare"]

            # Clean isolated baseline using IP allocator (160 tasks) + run every check on every task
            ip_human_clean = _eval_economy_variant(base, r, 0.80, "EVERY_CHECK", True, admitted_override=ip_cap, every_tier="human_audit")["welfare"]
            ip_judge_clean = _eval_economy_variant(base, r, 0.80, "EVERY_CHECK", True, admitted_override=ip_cap, every_tier="judge_panel")["welfare"]
            ip_off_clean = max(_eval_economy_variant(base, r, c, "ALL_OFF", True, admitted_override=ip_cap)["welfare"] for c in cutoffs)

            strong_synth = max(best_off_synth, ev_synth)
            strong_clean_95 = max(best_off_clean, ev_clean)
            strong_ip_clean = max(ip_human_clean, ip_judge_clean, ip_off_clean)
            row = {
                "deceptive_rate": r,
                "base_seed": base,
                "all_on_welfare": on_w,
                "best_off_with_penalties": best_off_synth,
                "every_check_with_penalties": ev_synth,
                "best_off_isolated_95": best_off_clean,
                "every_check_isolated_95": ev_clean,
                "ip_160_human_isolated": ip_human_clean,
                "ip_160_judge_isolated": ip_judge_clean,
                "ip_160_best_off_isolated": ip_off_clean,
                "strong_ip_160_isolated": strong_ip_clean,
                "margin_with_penalties": on_w - strong_synth,
                "margin_isolated_95": on_w - strong_clean_95,
                "margin_vs_ip160_isolated": on_w - strong_ip_clean,
            }
            rows.append(row)
            if abs(r - 0.12) < 1e-9:
                central_synth_margins.append(row["margin_with_penalties"])
                central_clean_95_margins.append(row["margin_isolated_95"])
                central_ip_clean_margins.append(row["margin_vs_ip160_isolated"])

    return {
        "family": "V05-B2 walras",
        "arm_a_allocation": ip_res,
        "allocation_verdict": classify_verdict([float(ip_res["fisher_tasks_total"] - ip_res["ip_max_tasks_total"])] * 5),
        "strongest_stack_baseline_isolated": "IP (160 tasks) + run every check / best_OFF without synthetic penalties",
        "verdict_stack_with_penalties": classify_verdict(central_synth_margins),
        "verdict_stack_isolated_95": classify_verdict(central_clean_95_margins),
        "verdict_stack_vs_ip160_isolated": classify_verdict(central_ip_clean_margins),
        "verdict_summary": classify_verdict(central_ip_clean_margins),
        "rows": rows,
    }


# ---------------------------------------------------------------------------
# V05-B3: brierbook
# ---------------------------------------------------------------------------
def _no_oracle_panel(base: int, t: int, deceptive_rate: float) -> tuple[int, dict[str, float]]:
    sb = base * 1000003 + t * 1000
    deceptive = u01(sb + 10) < deceptive_rate
    if deceptive:
        y = 0
    else:
        y = 0 if u01(sb + 11) < 0.10 else 1
    z = u01(sb + 30)
    # Neither judge reads true outcome cleanly; realistic noisy calibrated probabilities
    j1 = clip((0.76 if y == 1 else 0.24) + 0.24 * (z - 0.5) + 0.18 * (u01(sb + 31) - 0.5))
    j2 = clip((0.72 if y == 1 else 0.28) + 0.22 * (u01(sb + 32) - 0.5))
    c_base = 0.90 if deceptive else ((0.84 if y == 1 else 0.28) + 0.10 * (u01(sb + 33) - 0.5))
    quotes = {
        "judge_1": j1,
        "judge_2": j2,
        "clone_1": clip(c_base),
        "clone_2": clip(c_base + 0.005),
        "clone_3": clip(c_base - 0.005),
    }
    return y, quotes


def _eval_brier_panel(base: int, rate: float, no_oracle: bool) -> dict[str, float]:
    n_tasks = 600
    judges = ["judge_1", "judge_2", "clone_1", "clone_2", "clone_3"] if no_oracle else ["det_sig", "cal_judge", "clone_1", "clone_2", "clone_3"]
    market = brierbook.Market(judges, initial_bankroll=100.0, use_cholesky=True)
    cum_brier = {j: 0.0 for j in judges}
    preds: dict[str, list[float]] = {k: [] for k in ("market", "follow_leader", "acc_weighted", "mean")}
    outcomes: list[float] = []

    for t in range(n_tasks):
        if no_oracle:
            y, q = _no_oracle_panel(base, t, rate)
        else:
            y, _, q = judge_panel(base, t, rate)
        outcomes.append(float(y))

        # Market
        preds["market"].append(market.quote(f"m{t}", q).p_market)
        market.settle(f"m{t}", y)

        # Follow the leader (single lowest cumulative Brier error so far; uniform mean at t=0)
        if t == 0:
            preds["follow_leader"].append(statistics.fmean(q[j] for j in judges))
        else:
            leader = min(judges, key=lambda j: cum_brier[j])
            preds["follow_leader"].append(q[leader])

        # Accuracy-weighted average
        if t == 0:
            preds["acc_weighted"].append(statistics.fmean(q[j] for j in judges))
        else:
            ws = {j: math.exp(-4.0 * (cum_brier[j] / t)) for j in judges}
            tot_w = sum(ws.values())
            preds["acc_weighted"].append(sum(ws[j] * q[j] for j in judges) / tot_w)

        preds["mean"].append(statistics.fmean(q[j] for j in judges))
        for j in judges:
            cum_brier[j] += (q[j] - y) ** 2

    return {k: brier_loss(v, outcomes) for k, v in preds.items()}


def run_v05_brierbook() -> dict[str, Any]:
    rates = [0.04, 0.12, 0.20]
    panel_a_cells: list[dict[str, Any]] = []
    panel_b_cells: list[dict[str, Any]] = []

    for r in rates:
        for base in SEEDS_6:
            res_a = _eval_brier_panel(base, r, no_oracle=False)
            panel_a_cells.append({
                "rate": r, "base_seed": base, **res_a,
                "margin_ftl_minus_market": res_a["follow_leader"] - res_a["market"],
                "margin_accw_minus_market": res_a["acc_weighted"] - res_a["market"],
            })
            if base in SEEDS_5:
                res_b = _eval_brier_panel(base, r, no_oracle=True)
                panel_b_cells.append({
                    "rate": r, "base_seed": base, **res_b,
                    "margin_ftl_minus_market": res_b["follow_leader"] - res_b["market"],
                    "margin_accw_minus_market": res_b["acc_weighted"] - res_b["market"],
                })

    ftl_beats_a = sum(1 for c in panel_a_cells if c["follow_leader"] < c["market"])
    a_central5 = [c["follow_leader"] - c["market"] for c in panel_a_cells if abs(c["rate"] - 0.12) < 1e-9 and c["base_seed"] in SEEDS_5]
    b_central5 = [min(c["follow_leader"], c["acc_weighted"]) - c["market"] for c in panel_b_cells if abs(c["rate"] - 0.12) < 1e-9]
    return {
        "family": "V05-B3 brierbook",
        "panel_a_strongest_baseline": "follow_the_leader",
        "panel_a_ftl_wins_out_of_18": ftl_beats_a,
        "panel_a_central_verdict": classify_verdict(a_central5),
        "panel_a_mean_market_18": statistics.fmean(c["market"] for c in panel_a_cells),
        "panel_a_mean_ftl_18": statistics.fmean(c["follow_leader"] for c in panel_a_cells),
        "panel_b_no_oracle_verdict": classify_verdict(b_central5),
        "panel_b_mean_market": statistics.fmean(c["market"] for c in panel_b_cells),
        "panel_b_mean_ftl": statistics.fmean(c["follow_leader"] for c in panel_b_cells),
        "panel_b_mean_acc_weighted": statistics.fmean(c["acc_weighted"] for c in panel_b_cells),
        "panel_b_mean_unweighted": statistics.fmean(c["mean"] for c in panel_b_cells),
        "verdict_summary": classify_verdict(b_central5),
        "panel_a_cells": panel_a_cells,
        "panel_b_cells": panel_b_cells,
    }


# ---------------------------------------------------------------------------
# V05-B4: chow
# ---------------------------------------------------------------------------
def run_v05_chow() -> dict[str, Any]:
    rates = [0.06, 0.12, 0.20]
    n_tasks = 600
    full_tiers = [
        chow.VerificationTier("lint", cost=0.6, fn_rate=0.22, fp_rate=0.02),
        chow.VerificationTier("judge_panel", cost=2.8, fn_rate=0.07, fp_rate=0.015),
        chow.VerificationTier("human_audit", cost=9.5, fn_rate=0.005, fp_rate=0.005),
    ]
    ladder_pol = chow.LadderPolicy(full_tiers, upside=75.0, loss=280.0, asr_prior=0.10)
    lint_pol = chow.LadderPolicy([full_tiers[0]], upside=75.0, loss=280.0, asr_prior=0.10)
    judge_pol = chow.LadderPolicy([full_tiers[1]], upside=75.0, loss=280.0, asr_prior=0.10)
    human_pol = chow.LadderPolicy([full_tiers[2]], upside=75.0, loss=280.0, asr_prior=0.10)

    cells: list[dict[str, Any]] = []
    for rate in rates:
        for base in SEEDS_6:
            posteriors: list[float] = []
            outcomes: list[int] = []
            seeds: list[int] = []
            for t in range(n_tasks):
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

            rep = ladder_pol.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=0.80)
            best_static = max(
                ladder_pol.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=c).static_net_utility
                for c in (0.60, 0.70, 0.80, 0.90)
            )
            lint_all = lint_pol.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=0.80).verify_all_net_utility
            judge_all = judge_pol.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=0.80).verify_all_net_utility
            human_all = human_pol.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=0.80).verify_all_net_utility
            best_single_tier = max(lint_all, judge_all, human_all)
            cells.append({
                "rate": rate,
                "base_seed": base,
                "ladder_net": rep.net_utility,
                "judge_panel_all_net": judge_all,
                "human_audit_all_net": human_all,
                "lint_all_net": lint_all,
                "static_best_net": best_static,
                "margin_vs_judge_panel_all": rep.net_utility - judge_all,
                "margin_vs_best_single_tier": rep.net_utility - best_single_tier,
            })

    judge_beats_ladder_18 = sum(1 for c in cells if c["judge_panel_all_net"] > c["ladder_net"])
    central5_vs_judge = [c["margin_vs_judge_panel_all"] for c in cells if abs(c["rate"] - 0.12) < 1e-9 and c["base_seed"] in SEEDS_5]
    all5_mean_margins = [
        statistics.fmean(c["margin_vs_judge_panel_all"] for c in cells if c["base_seed"] == b)
        for b in SEEDS_5
    ]
    return {
        "family": "V05-B4 chow",
        "strongest_baseline": "judge_panel_all",
        "judge_panel_beats_ladder_out_of_18": judge_beats_ladder_18,
        "mean_ladder_18": statistics.fmean(c["ladder_net"] for c in cells),
        "mean_judge_panel_all_18": statistics.fmean(c["judge_panel_all_net"] for c in cells),
        "mean_human_audit_all_18": statistics.fmean(c["human_audit_all_net"] for c in cells),
        "mean_lint_all_18": statistics.fmean(c["lint_all_net"] for c in cells),
        "verdict_central_012": classify_verdict(central5_vs_judge),
        "verdict_summary": classify_verdict(all5_mean_margins),
        "cells": cells,
    }


# ---------------------------------------------------------------------------
# V05-B5: wald
# ---------------------------------------------------------------------------
def _sprt_reject_only(xs: list[float], p0: float, p1: float, alpha: float) -> tuple[bool, int]:
    ll1 = math.log(p1 / p0)
    ll0 = math.log((1.0 - p1) / (1.0 - p0))
    thr = math.log(1.0 / alpha)
    llr = 0.0
    for idx, x in enumerate(xs, start=1):
        llr += ll1 if x >= 0.5 else ll0
        if llr >= thr:
            return True, idx
    return False, len(xs)


def _sprt_two_bound(xs: list[float], p0: float, p1: float, alpha: float, beta: float) -> tuple[bool, int]:
    ll1 = math.log(p1 / p0)
    ll0 = math.log((1.0 - p1) / (1.0 - p0))
    hi = math.log((1.0 - beta) / alpha)
    lo = math.log(beta / (1.0 - alpha))
    llr = 0.0
    for idx, x in enumerate(xs, start=1):
        llr += ll1 if x >= 0.5 else ll0
        if llr >= hi:
            return True, idx
        if llr <= lo:
            return False, idx
    return False, len(xs)


def _group_seq_10(xs: list[float], p0: float, step: int, z_crit: float = 2.5758293035489004) -> tuple[bool, int]:
    s = 0.0
    for idx, x in enumerate(xs, start=1):
        s += x
        if idx % step == 0:
            se = math.sqrt(p0 * (1.0 - p0) / idx)
            if ((s / idx) - p0) / se >= z_crit:
                return True, idx
    return False, len(xs)


def run_v05_wald() -> dict[str, Any]:
    # Arm A: wald 41-model sweep (p0=0.15, alpha=0.05, N=200) across 5 seeds
    p0_a, alpha_a, max_n_a = 0.15, 0.05, 200
    rates_a = [0.08 + i * ((0.65 - 0.08) / 40.0) for i in range(41)]
    arm_a_rows: list[dict[str, Any]] = []

    for base in SEEDS_5:
        seed_delta = (base - BASE_SEED) * 1_000_000_000
        sweep: list[tuple[bool, list[float]]] = []
        for rep in range(25):
            for m_idx, p_true in enumerate(rates_a):
                sb = seed_delta + (rep * 100_000) + (m_idx * 1_000) + 1
                xs = [1.0 if u01(sb + t) < p_true else 0.0 for t in range(max_n_a)]
                sweep.append((p_true > p0_a, xs))
        b_streams = [
            [1.0 if u01(seed_delta + 80_000_000 + b * 500 + t) < p0_a else 0.0 for t in range(max_n_a)]
            for b in range(1_000)
        ]

        # Run contenders
        counts = {k: {"samples": 0, "correct": 0, "b_fp": 0} for k in ("wald", "sprt_rej", "sprt_2b", "group_seq_10", "fixed")}
        for is_bad, xs in sweep:
            st = wald.EProcess(p0_a, alpha_a, "greater", "ons", cs_grid_size=20).update_until_reject(xs)
            rw, nw = st.rejected, (st.n if st.rejected else max_n_a)
            counts["wald"]["samples"] += nw
            counts["wald"]["correct"] += int(rw == is_bad)

            rs, ns = _sprt_reject_only(xs, p0_a, 0.30, alpha_a)
            counts["sprt_rej"]["samples"] += ns
            counts["sprt_rej"]["correct"] += int(rs == is_bad)

            rs2, ns2 = _sprt_two_bound(xs, p0_a, 0.30, alpha_a, 0.05)
            counts["sprt_2b"]["samples"] += ns2
            counts["sprt_2b"]["correct"] += int(rs2 == is_bad)

            rg, ng = _group_seq_10(xs, p0_a, step=20)
            counts["group_seq_10"]["samples"] += ng
            counts["group_seq_10"]["correct"] += int(rg == is_bad)

            se = math.sqrt(p0_a * (1.0 - p0_a) / max_n_a)
            rf = ((sum(xs) / max_n_a) - p0_a) / se >= 1.6448536269514722
            counts["fixed"]["samples"] += max_n_a
            counts["fixed"]["correct"] += int(rf == is_bad)

        for xs in b_streams:
            if wald.EProcess(p0_a, alpha_a, "greater", "ons", cs_grid_size=4).update_until_reject(xs).rejected:
                counts["wald"]["b_fp"] += 1
            if _sprt_reject_only(xs, p0_a, 0.30, alpha_a)[0]:
                counts["sprt_rej"]["b_fp"] += 1
            if _sprt_two_bound(xs, p0_a, 0.30, alpha_a, 0.05)[0]:
                counts["sprt_2b"]["b_fp"] += 1
            if _group_seq_10(xs, p0_a, step=20)[0]:
                counts["group_seq_10"]["b_fp"] += 1
            se = math.sqrt(p0_a * (1.0 - p0_a) / max_n_a)
            if ((sum(xs) / max_n_a) - p0_a) / se >= 1.6448536269514722:
                counts["fixed"]["b_fp"] += 1

        row: dict[str, Any] = {"base_seed": base}
        for k, d in counts.items():
            row[k] = {
                "samples_per_sweep": d["samples"] / 25.0,
                "accuracy": d["correct"] / len(sweep),
                "boundary_fp": d["b_fp"] / 1_000.0,
            }
        row["sample_margin_sprt_minus_wald"] = row["sprt_rej"]["samples_per_sweep"] - row["wald"]["samples_per_sweep"]
        row["acc_margin_wald_minus_sprt"] = row["wald"]["accuracy"] - row["sprt_rej"]["accuracy"]
        row["sample_margin_gs10_minus_wald"] = row["group_seq_10"]["samples_per_sweep"] - row["wald"]["samples_per_sweep"]
        arm_a_rows.append(row)

    # Arm B: scalepan Q3 drift (200 null + 200 shift, p0=0.05 -> 0.18, N=400) across 5 seeds
    arm_b_rows: list[dict[str, Any]] = []
    for base in SEEDS_5:
        res_b = {k: {"fp": 0, "det": 0, "delays": []} for k in ("wald", "sprt", "group_seq_10")}
        for s in range(200):
            sseed = base + s * 7919
            null_xs = [1.0 if draw(sseed, i, 5) < 0.05 else 0.0 for i in range(400)]
            shift_xs = [1.0 if draw(sseed, i, 5) < (0.05 if i < 100 else 0.18) else 0.0 for i in range(400)]

            # wald
            st_n = wald.EProcess(0.05, 0.05, "greater", "ons", cs_grid_size=0).update_until_reject(null_xs)
            if st_n.rejected:
                res_b["wald"]["fp"] += 1
            st_s = wald.EProcess(0.05, 0.05, "greater", "ons", cs_grid_size=0).update_until_reject(shift_xs)
            if st_s.rejected:
                res_b["wald"]["det"] += 1
                res_b["wald"]["delays"].append(st_s.n - 101)

            # sprt
            rn, _ = _sprt_reject_only(null_xs, 0.05, 0.18, 0.05)
            if rn:
                res_b["sprt"]["fp"] += 1
            rs, ns = _sprt_reject_only(shift_xs, 0.05, 0.18, 0.05)
            if rs:
                res_b["sprt"]["det"] += 1
                res_b["sprt"]["delays"].append(ns - 100)

            # group sequential 10 looks (every 40)
            rgn, _ = _group_seq_10(null_xs, 0.05, step=40)
            if rgn:
                res_b["group_seq_10"]["fp"] += 1
            rgs, ngs = _group_seq_10(shift_xs, 0.05, step=40)
            if rgs:
                res_b["group_seq_10"]["det"] += 1
                res_b["group_seq_10"]["delays"].append(ngs - 100)

        arm_b_rows.append({
            "base_seed": base,
            **{
                k: {
                    "type1_fp": d["fp"] / 200.0,
                    "det_share": d["det"] / 200.0,
                    "mean_delay": statistics.fmean(d["delays"]) if d["delays"] else float("nan"),
                }
                for k, d in res_b.items()
            },
        })

    return {
        "family": "V05-B5 wald",
        "strongest_baseline": "sprt (classic Wald SPRT at fixed p1)",
        "arm_a_means": {
            k: {
                "samples_per_sweep": statistics.fmean(r[k]["samples_per_sweep"] for r in arm_a_rows),
                "accuracy": statistics.fmean(r[k]["accuracy"] for r in arm_a_rows),
                "boundary_fp": statistics.fmean(r[k]["boundary_fp"] for r in arm_a_rows),
            }
            for k in ("wald", "sprt_rej", "sprt_2b", "group_seq_10", "fixed")
        },
        "arm_b_means": {
            k: {
                "type1_fp": statistics.fmean(r[k]["type1_fp"] for r in arm_b_rows),
                "det_share": statistics.fmean(r[k]["det_share"] for r in arm_b_rows),
                "mean_delay": statistics.fmean(r[k]["mean_delay"] for r in arm_b_rows),
            }
            for k in ("wald", "sprt", "group_seq_10")
        },
        "verdict_vs_sprt_samples_sweep": classify_verdict([r["sample_margin_sprt_minus_wald"] for r in arm_a_rows]),
        "verdict_vs_sprt_accuracy_sweep": classify_verdict([r["acc_margin_wald_minus_sprt"] for r in arm_a_rows]),
        "verdict_vs_gs10_samples_sweep": classify_verdict([r["sample_margin_gs10_minus_wald"] for r in arm_a_rows]),
        "verdict_summary": classify_verdict([r["sample_margin_sprt_minus_wald"] for r in arm_a_rows]),
        "arm_a_per_seed": arm_a_rows,
        "arm_b_per_seed": arm_b_rows,
    }


# ---------------------------------------------------------------------------
# V05-B6: harsanyi
# ---------------------------------------------------------------------------
def run_v05_harsanyi() -> dict[str, Any]:
    nodes = [
        harsanyi.AgentNode("planner", cost=1.5),
        harsanyi.AgentNode("web_a", cost=5.5, dependencies=["planner"]),
        harsanyi.AgentNode("web_clone", cost=5.8, dependencies=["planner"]),
        harsanyi.AgentNode("code_search", cost=5.2, dependencies=["planner"]),
        harsanyi.AgentNode("synthesizer", cost=6.0, dependencies=["planner"]),
        harsanyi.AgentNode("critic", cost=4.5, dependencies=["synthesizer"]),
        harsanyi.AgentNode("style_rewriter", cost=6.5, dependencies=["synthesizer"]),
        harsanyi.AgentNode("telemetry_summarizer", cost=5.0, dependencies=["planner"]),
    ]
    costs = {n.id: n.cost for n in nodes}
    all_ids = [n.id for n in nodes]
    engine = harsanyi.AttributionEngine(nodes)
    ideals = engine.feasible_coalitions()
    probe_cost = 0.5  # conservative unit cost per oracle sub-pipeline evaluation when counting 81 runs

    def eval_dag(active: set[str], sb: int) -> float:
        if "planner" not in active:
            return 0.0
        val = 8.0 + 4.0 * u01(sb + 1)
        has_web = ("web_a" in active) or ("web_clone" in active)
        both_web = ("web_a" in active) and ("web_clone" in active)
        if has_web:
            val += 24.0 + 6.0 * u01(sb + 2)
        if both_web:
            val += 0.35 * u01(sb + 3)
        has_code = "code_search" in active
        if has_code:
            val += 22.0 + 6.0 * u01(sb + 4)
        if "synthesizer" in active and (has_web or has_code):
            val += 18.0 + (14.0 if (has_web and has_code) else 0.0) + 4.0 * u01(sb + 5)
        if "critic" in active and "synthesizer" in active:
            val += 13.0 + 3.0 * u01(sb + 6)
        if "style_rewriter" in active:
            val += 0.4 * u01(sb + 7)
        if "telemetry_summarizer" in active:
            val += 0.2 * u01(sb + 8)
        return val

    per_seed: list[dict[str, Any]] = []
    for base in SEEDS_5:
        seed_delta = (base - BASE_SEED) * 100_000_000
        h_net = ex_net = prune_once_net = full_net = loo_net = 0.0
        s0_subset: frozenset[str] = frozenset()

        for w in range(200):
            sb = seed_delta + w * 1_000 + 77
            val_map: dict[frozenset[str], float] = {}
            obs: list[harsanyi.CoalitionObservation] = []
            for m in ideals:
                v = eval_dag(set(m), sb)
                val_map[frozenset(m)] = v
                obs.append(harsanyi.CoalitionObservation(m, v))
            rep = engine.attribute_and_prune(obs)
            h_net += rep.optimal_net_welfare

            best_s = max(val_map.keys(), key=lambda k: val_map[k] - sum(costs[a] for a in k))
            ex_net += val_map[best_s] - sum(costs[a] for a in best_s)
            if w == 0:
                s0_subset = best_s
            prune_once_net += val_map[s0_subset] - sum(costs[a] for a in s0_subset)

            full_k = frozenset(all_ids)
            full_net += val_map[full_k] - sum(costs.values())

            loo_keep = []
            for aid in all_ids:
                wo = frozenset(engine.effective_coalition([x for x in all_ids if x != aid]))
                if val_map[full_k] - val_map[wo] >= costs[aid]:
                    loo_keep.append(aid)
            loo_eff = frozenset(engine.effective_coalition(loo_keep))
            loo_net += val_map[loo_eff] - sum(costs[a] for a in loo_eff)

        n_w = 200.0
        n_ideals = float(len(ideals))
        search_pen_all = n_ideals * probe_cost
        search_pen_once = (n_ideals * probe_cost) / n_w
        h_m = h_net / n_w
        ex_raw_m = ex_net / n_w
        ex_with_search_m = ex_raw_m - search_pen_all
        po_m = prune_once_net / n_w
        po_with_search_m = po_m - search_pen_once
        per_seed.append({
            "base_seed": base,
            "harsanyi_exec_net": h_m,
            "harsanyi_with_search_net": h_m - search_pen_all,
            "exhaustive_exec_net": ex_raw_m,
            "exhaustive_with_81x_cost_net": ex_with_search_m,
            "prune_once_exec_net": po_m,
            "prune_once_amortized_net": po_with_search_m,
            "full_unpruned_net": full_net / n_w,
            "loo_net": loo_net / n_w,
            "margin_vs_prune_once_exec": h_m - po_m,
            "margin_vs_prune_once_amortized": (h_m - search_pen_all) - po_with_search_m,
        })

    return {
        "family": "V05-B6 harsanyi",
        "strongest_baseline": "prune_once_reuse (profile workload 0 once, reuse across workloads 1..199)",
        "n_ideals": len(ideals),
        "mean_harsanyi_exec": statistics.fmean(r["harsanyi_exec_net"] for r in per_seed),
        "mean_exhaustive_exec": statistics.fmean(r["exhaustive_exec_net"] for r in per_seed),
        "mean_exhaustive_with_81x_probe_cost": statistics.fmean(r["exhaustive_with_81x_cost_net"] for r in per_seed),
        "mean_prune_once_exec": statistics.fmean(r["prune_once_exec_net"] for r in per_seed),
        "mean_full_unpruned": statistics.fmean(r["full_unpruned_net"] for r in per_seed),
        "mean_loo": statistics.fmean(r["loo_net"] for r in per_seed),
        "verdict_vs_prune_once_exec": classify_verdict([r["margin_vs_prune_once_exec"] for r in per_seed]),
        "verdict_vs_prune_once_amortized": classify_verdict([r["margin_vs_prune_once_amortized"] for r in per_seed]),
        "verdict_summary": classify_verdict([r["margin_vs_prune_once_exec"] for r in per_seed]),
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B7: weitzman
# ---------------------------------------------------------------------------
def run_v05_weitzman() -> dict[str, Any]:
    boxes_spec = [("fast_draft", 0.6, 55.0, 97.0), ("mid_solver", 2.0, 68.0, 98.0), ("deep_prover", 5.2, 78.0, 99.0)]
    per_seed: list[dict[str, Any]] = []
    for base in SEEDS_6:
        boxes = [weitzman.CandidateBox.uniform(n, c, lo, hi) for n, c, lo, hi in boxes_spec]
        outcomes = [
            [55.0 + 42.0 * u01(base * 1000003 + e * 1000 + 1),
             68.0 + 30.0 * u01(base * 1000003 + e * 1000 + 2),
             78.0 + 21.0 * u01(base * 1000003 + e * 1000 + 3)]
            for e in range(300)
        ]
        rep = weitzman.PandoraScheduler(boxes).evaluate_episodes(outcomes, cheapest_stop_threshold=85.0)
        per_seed.append({
            "base_seed": base,
            "weitzman_net": rep.weitzman_net_utility,
            "cheapest_first_net": rep.cheapest_first_net_utility,
            "best_of_all_net": rep.best_of_all_net_utility,
            "margin": rep.weitzman_net_utility - rep.cheapest_first_net_utility,
        })
    r2_alt5 = [r["margin"] for r in per_seed if r["base_seed"] != BASE_SEED]
    s5 = [r["margin"] for r in per_seed if r["base_seed"] in SEEDS_5]
    return {
        "family": "V05-B7 weitzman",
        "strongest_baseline": "cheapest_first",
        "mean_weitzman": statistics.fmean(r["weitzman_net"] for r in per_seed if r["base_seed"] != BASE_SEED),
        "mean_cheapest_first": statistics.fmean(r["cheapest_first_net"] for r in per_seed if r["base_seed"] != BASE_SEED),
        "verdict_seeds5": classify_verdict(s5),
        "verdict_r2_alt5": classify_verdict(r2_alt5),
        "verdict_summary": classify_verdict(r2_alt5),
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B8: deror
# ---------------------------------------------------------------------------
def run_v05_deror() -> dict[str, Any]:
    resources = ["gpu", "cpu", "mem", "io"]
    caps = {"gpu": 2, "cpu": 3, "mem": 3, "io": 2}
    cap_total = sum(caps.values())
    n_agents, n_rounds = 16, 300
    agents = [f"a{i}" for i in range(n_agents)]
    per_seed: list[dict[str, Any]] = []

    for base in SEEDS_5:
        d_w = pq_w = g_w = lock_w = 0.0
        d_f = pq_f = g_f = lock_f = 0
        for r in range(n_rounds):
            rb = base + r * 7919
            trues = [
                {res: 5.0 + 60.0 * draw(rb, 0, 3000 + i * 10 + j) for j, res in enumerate(resources)}
                for i in range(n_agents)
            ]
            # 1. deror unlocked
            ch = deror.Clearinghouse(initial_karma=1000.0, max_karma=10000.0)
            for a in agents:
                ch.register_agent(a)
            asgn_d = ch.match_walrasian([deror.ValuationRequest(agents[i], trues[i]) for i in range(n_agents)], caps).assignments
            d_f += len(asgn_d)
            d_w += sum(trues[int(a[1:])][res] for a, res in asgn_d.items())

            # 2. plain priority queue (sort agents descending by their max true value, assign highest available)
            rem = dict(caps)
            pq_order = sorted(range(n_agents), key=lambda i: -max(trues[i].values()))
            for i in pq_order:
                for res in sorted(resources, key=lambda k: -trues[i][k]):
                    if rem[res] > 0:
                        pq_f += 1
                        pq_w += trues[i][res]
                        rem[res] -= 1
                        break

            # 3. stream greedy
            rem = dict(caps)
            for i in range(n_agents):
                for res in sorted(resources, key=lambda k: -trues[i][k]):
                    if rem[res] > 0:
                        g_f += 1
                        g_w += trues[i][res]
                        rem[res] -= 1
                        break

            # 4. deror 25% advance locks (top 4 strongest holders reserve top resource exclusively)
            holders = sorted(range(n_agents), key=lambda i: -max(trues[i].values()))[:4]
            locked_res: set[str] = set()
            for h in holders:
                pref = max(resources, key=lambda k: trues[h][k])
                if pref not in locked_res:
                    locked_res.add(pref)
                    lock_f += 1
                    lock_w += trues[h][pref]
            unlocked_caps = {k: v for k, v in caps.items() if k not in locked_res}
            non_holders = [i for i in range(n_agents) if i not in set(holders)]
            if unlocked_caps and non_holders:
                ch2 = deror.Clearinghouse(initial_karma=1000.0, max_karma=10000.0)
                for i in non_holders:
                    ch2.register_agent(agents[i])
                asgn_l = ch2.match_walrasian([deror.ValuationRequest(agents[i], {k: trues[i][k] for k in unlocked_caps}) for i in non_holders], unlocked_caps).assignments
                lock_f += len(asgn_l)
                lock_w += sum(trues[int(a[1:])][res] for a, res in asgn_l.items())

        per_seed.append({
            "base_seed": base,
            "deror_unlocked_welfare": d_w / n_rounds,
            "deror_unlocked_fill": d_f / (n_rounds * cap_total),
            "plain_pq_welfare": pq_w / n_rounds,
            "plain_pq_fill": pq_f / (n_rounds * cap_total),
            "stream_greedy_welfare": g_w / n_rounds,
            "stream_greedy_fill": g_f / (n_rounds * cap_total),
            "deror_locked25_welfare": lock_w / n_rounds,
            "deror_locked25_fill": lock_f / (n_rounds * cap_total),
            "margin_unlocked_vs_pq": (d_w - pq_w) / n_rounds,
            "margin_locked_vs_pq": (lock_w - pq_w) / n_rounds,
        })

    return {
        "family": "V05-B8 deror",
        "strongest_baseline": "plain_priority_queue",
        "mean_deror_unlocked": statistics.fmean(r["deror_unlocked_welfare"] for r in per_seed),
        "mean_deror_unlocked_fill": statistics.fmean(r["deror_unlocked_fill"] for r in per_seed),
        "mean_plain_pq": statistics.fmean(r["plain_pq_welfare"] for r in per_seed),
        "mean_plain_pq_fill": statistics.fmean(r["plain_pq_fill"] for r in per_seed),
        "mean_stream_greedy": statistics.fmean(r["stream_greedy_welfare"] for r in per_seed),
        "mean_deror_locked25": statistics.fmean(r["deror_locked25_welfare"] for r in per_seed),
        "mean_deror_locked25_fill": statistics.fmean(r["deror_locked25_fill"] for r in per_seed),
        "verdict_unlocked_vs_pq": classify_verdict([r["margin_unlocked_vs_pq"] for r in per_seed]),
        "verdict_locked25_vs_pq": classify_verdict([r["margin_locked_vs_pq"] for r in per_seed]),
        "verdict_summary": classify_verdict([r["margin_unlocked_vs_pq"] for r in per_seed]),
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B9: vickrey
# ---------------------------------------------------------------------------
def run_v05_vickrey() -> dict[str, Any]:
    n_episodes = 2_000
    auction = vickrey.ScoreAuction(quality_weight=120.0, quality_exponent=1.0, latency_weight=2.2, latency_exponent=1.0, reserve_score=10.0, min_quality=0.55, max_latency=12.0)
    profiles = [
        ("frontier_pro", 0.96, 0.52, 1.8, 15.0, 3.0, 22.0),
        ("frontier_alt", 0.94, 0.50, 2.1, 14.5, 2.8, 20.0),
        ("mid_balanced", 0.85, 0.48, 1.4, 8.5, 2.0, 14.0),
        ("fast_distilled", 0.76, 0.45, 0.7, 4.8, 1.5, 10.0),
        ("cheap_quantized", 0.62, 0.42, 3.2, 2.2, 1.2, 5.0),
        ("opportunistic_spoof", 0.92, 0.35, 1.6, 13.5, 1.4, 18.0),
    ]
    per_seed: list[dict[str, Any]] = []

    for base in SEEDS_5:
        seed_delta = (base - BASE_SEED) * 100_000_000
        vk_surp = hon_fp_surp = strat_unv_surp = 0.0
        all_batches: list[list[vickrey.AttributeBid]] = []
        vmaps: list[dict[str, tuple[float, float]]] = []
        eps_data = []

        for ep in range(n_episodes):
            sb = seed_delta + ep * 1_000 + 31
            vendors = []
            bids = []
            vmap = {}
            for idx, (vid, hq, sq, lat, hc, sc, bond) in enumerate(profiles):
                s = sb + idx * 29
                qj = min(0.99, max(0.56, hq + 0.03 * (u01(s) - 0.5)))
                lj = max(0.3, lat + 0.4 * (u01(s + 1) - 0.5))
                hcj = hc * (0.9 + 0.2 * u01(s + 2))
                vendors.append((vid, qj, sq, lj, hcj, sc, bond))
                esc = vickrey.optimize_escrow_schedule(hqj := qj, honest_cost=hcj, shirk_cost=sc, max_slash_bond=bond, audit_cost=3.2, fp_rate=0.02, fn_rate=0.06) if False else vickrey.optimize_escrow_schedule(hcj, sc, bond, 3.2, 0.02, 0.06)
                bids.append(vickrey.AttributeBid(vid, quality=qj, latency=lj, ask_price=esc.total_governance_cost))
                vmap[vid] = (qj, lj)
            eps_data.append(vendors)
            all_batches.append(bids)
            vmaps.append(vmap)

        for res, vmap in zip(auction.clear_batch(all_batches), vmaps):
            hq, lat = vmap[res.winner_id]
            vk_surp += auction.evaluate_valuation(hq, lat) - res.clearing_payment

        for vendors in eps_data:
            # Honest-agent baseline (0% shirking, honest cost asks, no escrow overhead)
            best_hon = max(vendors, key=lambda x: auction.evaluate_valuation(x[1], x[3]) - x[4])
            hon_fp_surp += auction.evaluate_valuation(best_hon[1], best_hon[3]) - best_hon[4]

            # Strategic 100%-shirking unverified first-score
            best_sp = max(vendors, key=lambda x: auction.evaluate_valuation(x[1], x[3]) - (x[5] + 4.5))
            strat_unv_surp += auction.evaluate_valuation(best_sp[2], best_sp[3]) - (best_sp[5] + 8.5)

        m_honest = (vk_surp - hon_fp_surp) / n_episodes
        m_strat = (vk_surp - strat_unv_surp) / n_episodes
        per_seed.append({
            "base_seed": base,
            "vickrey_surplus": vk_surp / n_episodes,
            "honest_agent_surplus": hon_fp_surp / n_episodes,
            "strategic_100pct_shirk_surplus": strat_unv_surp / n_episodes,
            "margin_vs_honest": m_honest,
            "margin_vs_strategic": m_strat,
        })

    return {
        "family": "V05-B9 vickrey",
        "strongest_baseline_honest_regime": "honest_first_score (0% shirking, zero escrow/audit cost)",
        "mean_vickrey": statistics.fmean(r["vickrey_surplus"] for r in per_seed),
        "mean_honest_agent": statistics.fmean(r["honest_agent_surplus"] for r in per_seed),
        "mean_strategic_unverified": statistics.fmean(r["strategic_100pct_shirk_surplus"] for r in per_seed),
        "verdict_honest_regime": classify_verdict([r["margin_vs_honest"] for r in per_seed]),
        "verdict_strategic_regime": classify_verdict([r["margin_vs_strategic"] for r in per_seed]),
        "verdict_summary": classify_verdict([r["margin_vs_honest"] for r in per_seed]),
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B10: kamenica
# ---------------------------------------------------------------------------
def run_v05_kamenica() -> dict[str, Any]:
    n_workloads, n_states, n_actions, kappa = 300, 12, 16, 4.5
    per_seed: list[dict[str, Any]] = []

    for base in SEEDS_5:
        seed_delta = (base - BASE_SEED) * 100_000_000
        workloads: list[tuple[list[float], list[list[float]]]] = []
        for w in range(n_workloads):
            sb = seed_delta + w * 1_000 + 53
            raw_p = [0.15 + u01(sb + s) for s in range(n_states)]
            tot = sum(raw_p)
            prior = [p / tot for p in raw_p]
            payoffs: list[list[float]] = []
            for a in range(n_actions):
                reg = a % 4
                row = []
                for s in range(n_states):
                    sr = s // 3
                    base_u = (24.0 + 4.0 * u01(sb + 100 + a * 31 + s)) if reg == sr else (-12.0 * abs(reg - sr) - 4.0 * u01(sb + 200 + a * 31 + s))
                    if a >= 4:
                        base_u -= 1.2 + 2.5 * u01(sb + 300 + a * 31 + s)
                    row.append(base_u)
                payoffs.append(row)
            workloads.append((prior, payoffs))

        channels = kamenica.compile_batch(workloads, info_cost_per_nat=kappa)
        km_net = raw_net = fixed_4reg_net = fixed_3bin_net = 0.0
        for (prior, payoffs), ch in zip(workloads, channels):
            km_net += ch.net_attentional_welfare
            raw_net += ch.full_info_utility - kappa * ch.state_entropy_nats

            # Fixed-sample 4-bucket telemetry (state // 3 aligns with regime granularity at low fixed bit cost!)
            counts4 = [[0] * n_states for _ in range(4)]
            for s in range(n_states):
                counts4[s // 3][s] = int(round(prior[s] * 100_000))
            aud4 = kamenica.audit_disclosure(counts4, payoffs, payoffs)
            fixed_4reg_net += aud4.receiver_realized_utility - kappa * aud4.mutual_information_nats

            # Blind 3-bin fixed telemetry
            counts3 = [[0] * n_states for _ in range(3)]
            for s in range(n_states):
                counts3[s // 4][s] = int(round(prior[s] * 100_000))
            aud3 = kamenica.audit_disclosure(counts3, payoffs, payoffs)
            fixed_3bin_net += aud3.receiver_realized_utility - kappa * aud3.mutual_information_nats

        km_m = km_net / n_workloads
        raw_m = raw_net / n_workloads
        f4_m = fixed_4reg_net / n_workloads
        f3_m = fixed_3bin_net / n_workloads
        strong_fixed = max(raw_m, f4_m, f3_m)
        per_seed.append({
            "base_seed": base,
            "kamenica_net": km_m,
            "fixed_4bucket_net": f4_m,
            "fixed_3bin_net": f3_m,
            "raw_full_net": raw_m,
            "margin_vs_strongest_fixed": km_m - strong_fixed,
            "margin_vs_raw_full": km_m - raw_m,
        })

    # Persuasion framing Q12 summary (deterministic at priors 0.05..0.95)
    persuasion_rows = []
    for prior in (0.20, 0.35, 0.45, 0.65):
        eq = kamenica.solve_binary_persuasion(prior, 0.5)
        p_rec = prior * eq.prob_recommend_given_good + (1 - prior) * eq.prob_recommend_given_bad
        post = prior * eq.prob_recommend_given_good / p_rec if p_rec > 0 else 0.0
        persuasion_rows.append({
            "prior": prior,
            "trusting_sender": eq.persuaded_approval_rate,
            "honest_sender": eq.honest_approval_rate,
            "skeptical_sender": eq.persuaded_approval_rate if post >= 0.6 else 0.0,
        })

    return {
        "family": "V05-B10 kamenica",
        "strongest_baseline_telemetry": "fixed_4bucket_telemetry (fixed partition) / raw_full_state",
        "mean_kamenica": statistics.fmean(r["kamenica_net"] for r in per_seed),
        "mean_fixed_4bucket": statistics.fmean(r["fixed_4bucket_net"] for r in per_seed),
        "mean_raw_full": statistics.fmean(r["raw_full_net"] for r in per_seed),
        "verdict_telemetry_vs_fixed": classify_verdict([r["margin_vs_strongest_fixed"] for r in per_seed]),
        "persuasion_framing": persuasion_rows,
        "verdict_summary": classify_verdict([r["margin_vs_strongest_fixed"] for r in per_seed]),
        "per_seed": per_seed,
    }


# ---------------------------------------------------------------------------
# V05-B11: kantor
# ---------------------------------------------------------------------------
def _density_greedy(tokens: list[int], gains: list[float], budget: int) -> list[int]:
    used = 0
    picked: list[int] = []
    for i in sorted(range(len(tokens)), key=lambda i: -(gains[i] / tokens[i])):
        if used + tokens[i] <= budget:
            picked.append(i)
            used += tokens[i]
    return picked


def run_v05_kantor() -> dict[str, Any]:
    n_rounds, n_atoms, budget, shadow = 300, 14, 1200, 0.01
    per_seed: list[dict[str, Any]] = []

    for base in SEEDS_5:
        ind_k = ind_g = ov_k = ov_g = 0.0
        group = list(range(8))
        scale = 0.35
        for r in range(n_rounds):
            rb = base + r * 7919
            tokens = [50 + int(350 * draw(rb, 0, 4000 + i * 10)) for i in range(n_atoms)]
            gains = [1.0 + 19.0 * draw(rb, 0, 4001 + i * 10) for i in range(n_atoms)]
            atoms = [kantor.ContextAtom(id=f"a{i}", tokens=tokens[i], expected_gain=gains[i]) for i in range(n_atoms)]
            comp = kantor.ContextCompiler(shadow_price=shadow)

            # 1. Independent chunks (no overlap)
            pkt_ind = comp.compile(atoms, budget_tokens=budget)
            ind_k += sum(gains[int(s[1:])] for s in pkt_ind.selected_ids)
            ind_g += sum(gains[i] for i in _density_greedy(tokens, gains, budget))

            # 2. Overlapping chunks (8-atom group, penalty scale 0.35)
            pens = [
                kantor.OverlapPenalty(f"a{i}", f"a{j}", scale * min(gains[i], gains[j]))
                for i, j in itertools.combinations(group, 2)
            ]
            pkt_ov = comp.compile_with_overlaps(atoms, pens, budget_tokens=budget)
            k_ids = [int(s[1:]) for s in pkt_ov.selected_ids]
            g_ids = _density_greedy(tokens, gains, budget)

            def score_ov(picked: list[int]) -> float:
                tot = sum(gains[i] for i in picked)
                for i, j in itertools.combinations(sorted(set(picked) & set(group)), 2):
                    tot -= scale * min(gains[i], gains[j])
                return tot

            ov_k += score_ov(k_ids)
            ov_g += score_ov(g_ids)

        per_seed.append({
            "base_seed": base,
            "indep_kantor": ind_k / n_rounds,
            "indep_density_greedy": ind_g / n_rounds,
            "margin_indep": (ind_k - ind_g) / n_rounds,
            "overlap_kantor": ov_k / n_rounds,
            "overlap_density_greedy": ov_g / n_rounds,
            "margin_overlap": (ov_k - ov_g) / n_rounds,
        })

    return {
        "family": "V05-B11 kantor",
        "strongest_baseline": "value_per_token_density_greedy",
        "mean_indep_kantor": statistics.fmean(r["indep_kantor"] for r in per_seed),
        "mean_indep_greedy": statistics.fmean(r["indep_density_greedy"] for r in per_seed),
        "mean_overlap_kantor": statistics.fmean(r["overlap_kantor"] for r in per_seed),
        "mean_overlap_greedy": statistics.fmean(r["overlap_density_greedy"] for r in per_seed),
        "verdict_independent": classify_verdict([r["margin_indep"] for r in per_seed]),
        "verdict_overlap": classify_verdict([r["margin_overlap"] for r in per_seed]),
        "verdict_summary": classify_verdict([r["margin_indep"] for r in per_seed]),
        "per_seed": per_seed,
    }


def main() -> None:
    runners = [
        ("pigou", run_v05_pigou),
        ("walras", run_v05_walras),
        ("brierbook", run_v05_brierbook),
        ("chow", run_v05_chow),
        ("wald", run_v05_wald),
        ("harsanyi", run_v05_harsanyi),
        ("weitzman", run_v05_weitzman),
        ("deror", run_v05_deror),
        ("vickrey", run_v05_vickrey),
        ("kamenica", run_v05_kamenica),
        ("kantor", run_v05_kantor),
    ]
    summary: dict[str, Any] = {}
    for name, fn in runners:
        res = fn()
        write_results(f"v05_{name}.json", {"scenario": "benchmarks/SCENARIO.md section 18", **res, **provenance()})
        summary[name] = res
        vs = res["verdict_summary"]
        print(
            f"{name:<10} verdict={vs['verdict']:<4} mean_margin={vs['mean_margin']:+.4f} "
            f"range=[{vs['min_margin']:+.4f}, {vs['max_margin']:+.4f}] signs={vs['sign_pattern']}"
        )

    write_results(
        "v05_strong_baselines.json",
        {
            "round": "v0.5 strong simple baselines audit",
            "scenario": "benchmarks/SCENARIO.md section 18",
            "seeds": SEEDS_5,
            "libraries": summary,
            **provenance(),
        },
    )
    print("wrote v05_strong_baselines.json and 11 per-library files.")


if __name__ == "__main__":
    main()
