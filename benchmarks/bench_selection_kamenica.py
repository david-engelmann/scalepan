"""Q12 Information design: kamenica's binary persuasion across a
prior grid and rational inattention across an information-cost
grid, with receiver decision models as the axis.

Implements benchmarks/SCENARIO.md section 11 (Q12). Run:
    python benchmarks/bench_selection_kamenica.py
Writes benchmarks/results/selection_kamenica.json.
"""

from __future__ import annotations

from typing import Any

from common import provenance, write_results
from kamenica import InattentionCompiler, solve_binary_persuasion

THRESHOLD = 0.5
PRIORS = [round(0.05 * i, 2) for i in range(1, 20)]
INFO_COSTS = [0.05, 0.2, 0.5, 1.0]
RECEIVERS = ["trusting", "skeptical", "naive"]


def receiver_outcomes(prior: float) -> dict[str, dict[str, float]]:
    """Realized sender/receiver utility per receiver policy.

    Channel from the equilibrium object: P(recommend | good) and
    P(recommend | bad). Posteriors by Bayes. Receiver utility is
    +1 for approving good, -1 for approving bad, 0 for rejecting;
    sender utility is 1 per approval.
    """
    eq = solve_binary_persuasion(prior, THRESHOLD)
    p_rec_good = eq.prob_recommend_given_good
    p_rec_bad = eq.prob_recommend_given_bad
    p_rec = prior * p_rec_good + (1 - prior) * p_rec_bad
    post_rec = prior * p_rec_good / p_rec if p_rec > 0 else 0.0
    out: dict[str, dict[str, float]] = {}
    for policy in RECEIVERS:
        if policy == "trusting":
            approve_given_rec = 1.0
        elif policy == "skeptical":
            approve_given_rec = 1.0 if post_rec >= THRESHOLD + 0.1 else 0.0
        else:  # naive approves at the uninformative rate regardless
            approve_given_rec = p_rec
        approvals_good = prior * p_rec_good * approve_given_rec
        approvals_bad = (1 - prior) * p_rec_bad * approve_given_rec
        if policy == "naive":
            # naive approval does not condition on the signal at all
            approvals_good = prior * p_rec
            approvals_bad = (1 - prior) * p_rec
        out[policy] = {
            "sender_utility": approvals_good + approvals_bad,
            "receiver_utility": approvals_good - approvals_bad,
        }
    return out


def part_a() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for prior in PRIORS:
        eq = solve_binary_persuasion(prior, THRESHOLD)
        rows.append(
            {
                "prior": prior,
                "persuaded_approval_rate": eq.persuaded_approval_rate,
                "honest_approval_rate": eq.honest_approval_rate,
                "uninformative_approval_rate": eq.uninformative_approval_rate,
                "false_approval_inflation": eq.false_approval_inflation,
                "receivers": receiver_outcomes(prior),
            }
        )
    return rows


def part_b() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    prior = [1.0 / 3.0] * 3
    payoffs = [
        [1.0 if i == j else 0.0 for j in range(3)] for i in range(3)
    ]
    for cost in INFO_COSTS:
        channel = InattentionCompiler(prior, payoffs, cost).compile()
        rows.append(
            {
                "info_cost_per_nat": cost,
                "net_attentional_welfare": channel.net_attentional_welfare,
                "expected_gross_utility": channel.expected_gross_utility,
                "full_info_utility": channel.full_info_utility,
                "no_info_utility": channel.no_info_utility,
                "mutual_information_nats": channel.mutual_information_nats,
                "converged": channel.converged,
            }
        )
    return rows


def main() -> None:
    rows_a = part_a()
    rows_b = part_b()
    payload: dict[str, object] = {
        "question": "Q12 information design",
        "scenario": "benchmarks/SCENARIO.md section 11 (Q12)",
        "part_a_binary_persuasion": rows_a,
        "part_b_rational_inattention": rows_b,
        **provenance(),
    }
    path = write_results("selection_kamenica.json", payload)
    for row in rows_a[::6]:
        print(
            f"prior={row['prior']:.2f} persuaded={row['persuaded_approval_rate']:.3f} "
            f"honest={row['honest_approval_rate']:.3f} "
            f"uninformative={row['uninformative_approval_rate']:.3f} "
            f"trusting sender={row['receivers']['trusting']['sender_utility']:.3f} "
            f"skeptical sender={row['receivers']['skeptical']['sender_utility']:.3f}"
        )
    for row in rows_b:
        print(
            f"cost={row['info_cost_per_nat']:.2f} net_welfare={row['net_attentional_welfare']:.4f} "
            f"gross={row['expected_gross_utility']:.4f} MI={row['mutual_information_nats']:.4f} "
            f"converged={row['converged']}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
