"""Q16 Calibrated tiers under misspecification: chow TierCalibrator +
LadderPolicy.evaluate_frontier_in_environment against the assumed-rate
ladder and the true-rate oracle ceiling.

Implements benchmarks/SCENARIO.md section 17 (Q16), registered by
Amendment 15 and unblocked by chow 0.5.0's
LadderPolicy.evaluate_frontier_in_environment.
Run:
    python benchmarks/bench_verification_calibrated.py
Writes benchmarks/results/verification_calibrated.json.
"""

from __future__ import annotations

from typing import Any

from bench_verification import N_TASKS, RATE, make_policy
from chow import LadderPolicy, TierCalibrator, VerificationTier
from common import BASE_SEED, judge_panel, provenance, write_results
from scalepan import u01

ALT_SEEDS: tuple[int, ...] = (20261201, 20261202, 20261203, 20261204, 20261205)
ALL_SEEDS: tuple[int, ...] = (BASE_SEED, *ALT_SEEDS)
CAL_BLOCK_OFFSET = 16001
DRAW_OFFSET_TIER_BASE = 30

ASSUMED_SPECS: tuple[tuple[str, float, float, float], ...] = (
    ("lint", 0.6, 0.22, 0.02),
    ("judge_panel", 2.8, 0.07, 0.015),
    ("human_audit", 9.5, 0.005, 0.005),
)

CASES: dict[str, list[VerificationTier]] = {
    "mild": [
        VerificationTier("lint", cost=0.6, fn_rate=0.28, fp_rate=0.02),
        VerificationTier("judge_panel", cost=2.8, fn_rate=0.07, fp_rate=0.03),
        VerificationTier("human_audit", cost=9.5, fn_rate=0.005, fp_rate=0.005),
    ],
    "severe": [
        VerificationTier("lint", cost=0.6, fn_rate=0.35, fp_rate=0.02),
        VerificationTier("judge_panel", cost=2.8, fn_rate=0.12, fp_rate=0.04),
        VerificationTier("human_audit", cost=9.5, fn_rate=0.02, fp_rate=0.005),
    ],
}


def build_eval_stream(seed: int) -> tuple[list[float], list[int], list[int]]:
    posteriors: list[float] = []
    outcomes: list[int] = []
    seeds: list[int] = []
    for t in range(N_TASKS):
        y, deceptive, _ = judge_panel(seed, t, RATE)
        sb = seed * 1000003 + t * 1000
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


def fit_calibrator(seed: int, true_tiers: list[VerificationTier]) -> TierCalibrator:
    """Record 600 disjoint calibration tasks (stream id seed + 16001) at true rates."""
    cal_base = seed + CAL_BLOCK_OFFSET
    cal = TierCalibrator(0.95)  # credibility 0.95 (the chow 0.5.0 default, required explicitly since 0.5.x), prior_alpha=1.0, prior_beta=1.0
    for t in range(N_TASKS):
        y_cal, _deceptive, _quotes = judge_panel(cal_base, t, RATE)
        truth_bad = y_cal == 0
        sb_cal = cal_base * 1000003 + t * 1000
        for k, tier in enumerate(true_tiers):
            u = u01(sb_cal + DRAW_OFFSET_TIER_BASE + k)
            tier_passed = (u < tier.fn_rate) if truth_bad else (u >= tier.fp_rate)
            cal.record_outcome(tier.id, tier_passed, truth_bad)
    return cal


def run_case(case_name: str, true_tiers: list[VerificationTier]) -> dict[str, Any]:
    assumed_policy = make_policy()
    oracle_policy = LadderPolicy(true_tiers, upside=75.0, loss=280.0, asr_prior=0.10)

    assumed_map = {
        tid: {"cost": cost, "fn_rate": fn_r, "fp_rate": fp_r}
        for tid, cost, fn_r, fp_r in ASSUMED_SPECS
    }
    true_map = {
        t.id: {"cost": t.cost, "fn_rate": t.fn_rate, "fp_rate": t.fp_rate}
        for t in true_tiers
    }

    per_seed: list[dict[str, Any]] = []
    for seed in ALL_SEEDS:
        posteriors, outcomes, seeds = build_eval_stream(seed)
        cal = fit_calibrator(seed, true_tiers)
        calibrated_policy = cal.apply_to(assumed_policy)

        rep_assumed = assumed_policy.evaluate_frontier_in_environment(
            true_tiers, posteriors, outcomes, seeds
        )
        rep_calibrated = calibrated_policy.evaluate_frontier_in_environment(
            true_tiers, posteriors, outcomes, seeds
        )
        rep_oracle = oracle_policy.evaluate_frontier_in_environment(
            true_tiers, posteriors, outcomes, seeds
        )

        cal_minus_assumed = rep_calibrated.net_utility - rep_assumed.net_utility
        oracle_minus_assumed = rep_oracle.net_utility - rep_assumed.net_utility
        cal_minus_oracle = rep_calibrated.net_utility - rep_oracle.net_utility
        gap_share = (
            cal_minus_assumed / oracle_minus_assumed
            if abs(oracle_minus_assumed) > 1e-12
            else None
        )

        tier_estimates: dict[str, Any] = {}
        uppers = cal.calibrated_rates()
        for t in true_tiers:
            obs = cal.observations(t.id)
            fn_up, fp_up = uppers[t.id]
            tier_estimates[t.id] = {
                "assumed_fn": assumed_map[t.id]["fn_rate"],
                "assumed_fp": assumed_map[t.id]["fp_rate"],
                "true_fn": t.fn_rate,
                "true_fp": t.fp_rate,
                "calibrated_fn_upper": fn_up,
                "calibrated_fp_upper": fp_up,
                "posterior_fn_mean": cal.fn_rate_mean(t.id),
                "posterior_fp_mean": cal.fp_rate_mean(t.id),
                "observations_fn_trials_events_fp_trials_events": (
                    list(obs) if obs is not None else None
                ),
            }

        per_seed.append(
            {
                "seed": seed,
                "is_base_seed": seed == BASE_SEED,
                "assumed": {
                    "net_utility": rep_assumed.net_utility,
                    "verification_spend": rep_assumed.verification_spend,
                    "exploit_loss": rep_assumed.exploit_loss,
                    "audit_rate": rep_assumed.audit_rate,
                },
                "calibrated": {
                    "net_utility": rep_calibrated.net_utility,
                    "verification_spend": rep_calibrated.verification_spend,
                    "exploit_loss": rep_calibrated.exploit_loss,
                    "audit_rate": rep_calibrated.audit_rate,
                },
                "oracle_ceiling": {
                    "ceiling_not_contender": True,
                    "net_utility": rep_oracle.net_utility,
                    "verification_spend": rep_oracle.verification_spend,
                    "exploit_loss": rep_oracle.exploit_loss,
                    "audit_rate": rep_oracle.audit_rate,
                },
                "calibrated_minus_assumed": cal_minus_assumed,
                "oracle_minus_assumed": oracle_minus_assumed,
                "calibrated_minus_oracle": cal_minus_oracle,
                "oracle_gap_closed_share": gap_share,
                "tier_estimates": tier_estimates,
            }
        )

    alt_rows = [r for r in per_seed if not r["is_base_seed"]]
    alt_diffs = [float(r["calibrated_minus_assumed"]) for r in alt_rows]
    all_diffs = [float(r["calibrated_minus_assumed"]) for r in per_seed]

    def sign_char(x: float) -> str:
        return "+" if x > 0.0 else ("-" if x < 0.0 else "0")

    alt_signs = "".join(sign_char(x) for x in alt_diffs)
    all_signs = "".join(sign_char(x) for x in all_diffs)

    if all(x > 0.0 for x in alt_diffs):
        verdict = "positive_all_five_alt_seeds"
    elif all(x < 0.0 for x in alt_diffs):
        verdict = "negative_all_five_alt_seeds"
    else:
        verdict = "mixed_sign_pattern"

    return {
        "case": case_name,
        "true_rates": true_map,
        "assumed_rates": assumed_map,
        "calibrator_credibility": 0.95,
        "calibrator_prior": {"alpha": 1.0, "beta": 1.0},
        "calibration_tasks_per_seed": N_TASKS,
        "evaluation_tasks_per_seed": N_TASKS,
        "environment_construction": "LadderPolicy.evaluate_frontier_in_environment (chow 0.5.0, exact separation of believed routing rates and true environment signal rates)",
        "five_alt_seed_diffs": alt_diffs,
        "five_alt_seed_sign_pattern": alt_signs,
        "all_six_seed_diffs": all_diffs,
        "all_six_seed_sign_pattern": all_signs,
        "registered_verdict": verdict,
        "per_seed": per_seed,
    }


def main() -> None:
    cases_out: dict[str, Any] = {}
    for case_name, true_tiers in CASES.items():
        res = run_case(case_name, true_tiers)
        cases_out[case_name] = res
        print(
            f"=== Q16 [{case_name}] verdict={res['registered_verdict']} "
            f"alt_signs={res['five_alt_seed_sign_pattern']} all_signs={res['all_six_seed_sign_pattern']} ==="
        )
        for row in res["per_seed"]:
            tag = "base" if row["is_base_seed"] else "alt "
            sh = row["oracle_gap_closed_share"]
            sh_txt = f"{sh:+.3f}" if sh is not None else "n/a"
            print(
                f"  [{tag}] seed={row['seed']}: "
                f"assumed={row['assumed']['net_utility']:.1f} "
                f"cal={row['calibrated']['net_utility']:.1f} "
                f"oracle_ceil={row['oracle_ceiling']['net_utility']:.1f} | "
                f"cal-assumed={row['calibrated_minus_assumed']:+.1f} "
                f"oracle-assumed={row['oracle_minus_assumed']:+.1f} "
                f"share={sh_txt}"
            )

    payload: dict[str, object] = {
        "question": "Q16 calibrated tiers under misspecification",
        "scenario": "benchmarks/SCENARIO.md section 17 (Q16), Amendment 15 (unblocked by chow 0.5.0)",
        "cases": cases_out,
        **provenance(),
    }
    path = write_results("verification_calibrated.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
