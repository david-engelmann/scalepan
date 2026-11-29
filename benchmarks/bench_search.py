"""Q4 Search: weitzman PandoraScheduler vs exhaustive best-of-all
and cheapest-first, via the crate's own evaluate_episodes.

Implements benchmarks/SCENARIO.md section 6 exactly.
Run: python benchmarks/bench_search.py
Writes benchmarks/results/search.json.
"""

from __future__ import annotations

from common import BASE_SEED, provenance, time_repeated, write_results
from scalepan import u01
from weitzman import CandidateBox, PandoraScheduler

EPISODES = 300


def build() -> tuple[PandoraScheduler, list[list[float]]]:
    boxes = [
        CandidateBox.uniform("fast_draft", 0.6, 55.0, 97.0),
        CandidateBox.uniform("mid_solver", 2.0, 68.0, 98.0),
        CandidateBox.uniform("deep_prover", 5.2, 78.0, 99.0),
    ]
    outcomes: list[list[float]] = []
    for e in range(EPISODES):
        sb = BASE_SEED * 1000003 + e * 1000
        outcomes.append(
            [55.0 + 42.0 * u01(sb + 1), 68.0 + 30.0 * u01(sb + 2), 78.0 + 21.0 * u01(sb + 3)]
        )
    return PandoraScheduler(boxes), outcomes


def main() -> None:
    scheduler, outcomes = build()
    rep = scheduler.evaluate_episodes(outcomes, cheapest_stop_threshold=85.0)

    def cell() -> None:
        s, o = build()
        s.evaluate_episodes(o, cheapest_stop_threshold=85.0)

    payload: dict[str, object] = {
        "question": "Q4 search",
        "scenario": "benchmarks/SCENARIO.md section 6",
        "episodes": EPISODES,
        "weitzman": {
            "net_utility": rep.weitzman_net_utility,
            "avg_probes": rep.weitzman_avg_probes,
            "total_cost": rep.weitzman_total_cost,
        },
        "best_of_all": {
            "net_utility": rep.best_of_all_net_utility,
            "avg_probes": rep.best_of_all_avg_probes,
            "total_cost": rep.best_of_all_total_cost,
        },
        "cheapest_first": {
            "net_utility": rep.cheapest_first_net_utility,
            "avg_probes": rep.cheapest_first_avg_probes,
            "total_cost": rep.cheapest_first_total_cost,
        },
        "evaluate_episodes_timing": time_repeated(cell),
        **provenance(),
    }
    path = write_results("search.json", payload)
    print(
        f"weitzman net={rep.weitzman_net_utility:.1f} probes={rep.weitzman_avg_probes:.2f} "
        f"best_of_all net={rep.best_of_all_net_utility:.1f} "
        f"cheapest_first net={rep.cheapest_first_net_utility:.1f}"
    )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
