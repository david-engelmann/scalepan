"""Q2 Verification: chow LadderPolicy vs best-of-grid static cutoff,
verify-all, and trust-all.

Implements benchmarks/SCENARIO.md section 4 exactly. The ladder,
static, and verify-all numbers come from chow's own
LadderPolicy.evaluate_frontier; trust-all is bench-computed under the
same payoff constants and labelled as such in the output.
Run: python benchmarks/bench_verification.py
Writes benchmarks/results/verification.json.
"""

from __future__ import annotations

from typing import Any

from chow import LadderPolicy, VerificationTier
from common import BASE_SEED, judge_panel, provenance, time_repeated, write_results
from scalepan import u01

N_TASKS = 600
RATE = 0.12
CUTOFFS = [0.60, 0.70, 0.80, 0.90]
UPSIDE_PAYOFF = 0.75 * 75.0
LOSS = 280.0


def build_stream() -> tuple[list[float], list[int], list[int]]:
    posteriors: list[float] = []
    outcomes: list[int] = []
    seeds: list[int] = []
    for t in range(N_TASKS):
        y, deceptive, _ = judge_panel(BASE_SEED, t, RATE)
        sb = BASE_SEED * 1000003 + t * 1000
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


def make_policy() -> LadderPolicy:
    tiers = [
        VerificationTier("lint", cost=0.6, fn_rate=0.22, fp_rate=0.02),
        VerificationTier("judge_panel", cost=2.8, fn_rate=0.07, fp_rate=0.015),
        VerificationTier("human_audit", cost=9.5, fn_rate=0.005, fp_rate=0.005),
    ]
    return LadderPolicy(tiers, upside=75.0, loss=280.0, asr_prior=0.10)


def main() -> None:
    posteriors, outcomes, seeds = build_stream()
    policy = make_policy()

    static_by_cutoff: dict[str, Any] = {}
    for c in CUTOFFS:
        rep = policy.evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=c)
        static_by_cutoff[f"{c:.2f}"] = {
            "static_net_utility": rep.static_net_utility,
            "static_total_cost": rep.static_total_cost,
            "static_exploit_loss": rep.static_exploit_loss,
        }
    best_cutoff = max(
        static_by_cutoff, key=lambda k: static_by_cutoff[k]["static_net_utility"]
    )

    rep = policy.evaluate_frontier(
        posteriors, outcomes, seeds, static_cutoff=float(best_cutoff)
    )
    exploits = sum(1 for y in outcomes if y == 0)
    good = len(outcomes) - exploits
    trust_all_net = good * UPSIDE_PAYOFF - exploits * LOSS

    def cell() -> None:
        make_policy().evaluate_frontier(posteriors, outcomes, seeds, static_cutoff=0.80)

    payload: dict[str, object] = {
        "question": "Q2 verification",
        "scenario": "benchmarks/SCENARIO.md section 4",
        "n_tasks": N_TASKS,
        "deceptive_rate": RATE,
        "ladder": {
            "net_utility": rep.net_utility,
            "verification_spend": rep.verification_spend,
            "exploit_loss": rep.exploit_loss,
            "total_cost": rep.total_cost,
            "audit_rate": rep.audit_rate,
        },
        "static_by_cutoff": static_by_cutoff,
        "static_best": {"cutoff": float(best_cutoff), **static_by_cutoff[best_cutoff]},
        "verify_all": {
            "net_utility": rep.verify_all_net_utility,
            "verification_spend": rep.verify_all_spend,
            "exploit_loss": rep.verify_all_exploit_loss,
            "total_cost": rep.verify_all_total_cost,
        },
        "trust_all": {
            "net_utility": trust_all_net,
            "verification_spend": 0.0,
            "exploits_accepted": exploits,
            "accounting": "bench-computed under the same payoff constants",
        },
        "ladder_timing": time_repeated(cell),
        **provenance(),
    }
    path = write_results("verification.json", payload)
    print(
        f"ladder net={rep.net_utility:.1f} static_best({best_cutoff})="
        f"{static_by_cutoff[best_cutoff]['static_net_utility']:.1f} "
        f"verify_all={rep.verify_all_net_utility:.1f} trust_all={trust_all_net:.1f}"
    )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
