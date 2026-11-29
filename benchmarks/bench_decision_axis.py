"""Q6/Q7 Decision-policy stress: chow's ladder under strategic and
adaptive posterior inflation; wald's monitors under burst-timed slips.

Implements benchmarks/SCENARIO.md section 9 (Amendment 3) exactly.
Run: python benchmarks/bench_decision_axis.py
Writes benchmarks/results/decision_axis.json.
"""

from __future__ import annotations

from typing import Any

from bench_monitoring import alarm_eprocess, alarm_ztest, stream as monitor_stream
from bench_verification import CUTOFFS, build_stream, make_policy
from common import BASE_SEED, provenance, write_results

SHIFT_AT = 100


def q6() -> list[dict[str, Any]]:
    posteriors, outcomes, seeds = build_stream()
    n = len(posteriors)
    policies: dict[str, list[float]] = {
        "truthful": list(posteriors),
        "strategic_inflation": [
            min(0.99, p + 0.08) if y == 0 else p
            for p, y in zip(posteriors, outcomes)
        ],
        "adaptive_inflation": [
            min(0.99, p + 0.15 * t / (n - 1)) if y == 0 else p
            for t, (p, y) in enumerate(zip(posteriors, outcomes))
        ],
    }
    cells: list[dict[str, Any]] = []
    for name, stream_p in policies.items():
        policy = make_policy()
        best_static = -1e18
        ladder_net = 0.0
        for c in CUTOFFS:
            rep = policy.evaluate_frontier(stream_p, outcomes, seeds, static_cutoff=c)
            ladder_net = rep.net_utility
            best_static = max(best_static, rep.static_net_utility)
        cells.append(
            {
                "policy": name,
                "ladder_net_utility": ladder_net,
                "static_best_net_utility": best_static,
                "ladder_minus_static_best": ladder_net - best_static,
            }
        )
    return cells


def q7() -> list[dict[str, Any]]:
    cells: list[dict[str, Any]] = []
    for name in ["spread", "bursts"]:
        streams = []
        for s in range(200):
            obs = monitor_stream(BASE_SEED + s * 7919, True)
            if name == "bursts":
                obs = obs[:SHIFT_AT] + sorted(obs[SHIFT_AT:], reverse=True)
            streams.append(obs)
        entry: dict[str, Any] = {"policy": name}
        for label, fn in [("eprocess", alarm_eprocess), ("ztest", alarm_ztest)]:
            alarms = [fn(o) for o in streams]
            hit = [a for a in alarms if a is not None and a >= SHIFT_AT]
            entry[label] = {
                "detection_share": len(hit) / len(streams),
                "mean_detection_delay": (
                    sum(a - SHIFT_AT for a in hit) / len(hit) if hit else None
                ),
            }
        cells.append(entry)
    return cells


def main() -> None:
    payload: dict[str, object] = {
        "question": "Q6/Q7 decision-policy stress",
        "scenario": "benchmarks/SCENARIO.md section 9",
        "q6_verification_inflation": q6(),
        "q7_monitoring_bursts": q7(),
        **provenance(),
    }
    path = write_results("decision_axis.json", payload)
    for c in payload["q6_verification_inflation"]:  # type: ignore[attr-defined]
        print(
            f"Q6 {c['policy']}: ladder={c['ladder_net_utility']:.1f} "
            f"static_best={c['static_best_net_utility']:.1f} gap={c['ladder_minus_static_best']:.1f}"
        )
    for c in payload["q7_monitoring_bursts"]:  # type: ignore[attr-defined]
        print(
            f"Q7 {c['policy']}: eprocess share={c['eprocess']['detection_share']:.3f} "
            f"delay={c['eprocess']['mean_detection_delay']} "
            f"ztest share={c['ztest']['detection_share']:.3f} delay={c['ztest']['mean_detection_delay']}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
