"""Q15 Admission under per-tenant budget caps: pigou's dynamic
congestion pricing when tenants' per-epoch spend is capped, on
Q13's streams with the registered tip rule.

Implements benchmarks/SCENARIO.md section 16 (Q15), registered by
Amendment 14. Run:
    python benchmarks/bench_externality_caps.py
Writes benchmarks/results/externality_caps.json.

Eight fixed tenants submit five requests each per epoch. Every
request carries priority_tip = 0.25 * its reported value (the
registered construction constant that makes spend material in a
regime whose bare form leaves it near zero). Caps bind on admitted
spend per tenant per epoch; welfare is always bench-side, on true
values, under Q13's welfare function.
"""

from __future__ import annotations

from typing import Any

from bench_externality import (
    CAPACITY,
    N_EPOCHS,
    N_REQUESTS,
    POLICIES,
    TARGET_USAGE,
    epoch_stream,
    multiplier,
    welfare,
)
from common import BASE_SEED, paired_bootstrap_ci, provenance, write_results
from pigou import AdmissionRequest, CongestionController, ResourceDimension

N_TENANTS = 8
PER_TENANT = N_REQUESTS // N_TENANTS
TIP_FRACTION = 0.25
CAP_ARMS: list[tuple[str, float | None]] = [
    ("uncapped", None),
    ("tight_12", 12.0),
    ("loose_30", 30.0),
]
STREAM_ID = 15001


def tenant_of(i: int) -> int:
    return i // PER_TENANT


def run_arm(policy: str, cap: float | None) -> dict[str, Any]:
    controller = CongestionController(
        [ResourceDimension("compute", CAPACITY, target_utilization=0.80, step_size=0.125)]
    )
    if cap is not None:
        for t in range(N_TENANTS):
            controller.set_tenant_budget(f"t{t}", cap)
    epoch_welfare: list[float] = []
    total_admitted = 0
    total_budget_rejections = 0
    tenant_value = [0.0] * N_TENANTS
    for e in range(N_EPOCHS):
        values, demands = epoch_stream(e)
        mult = multiplier(policy, e)
        requests = [
            AdmissionRequest(
                id=f"r{i}",
                value=values[i] * mult,
                demands={"compute": demands[i]},
                priority_tip=TIP_FRACTION * values[i] * mult,
                tenant_id=f"t{tenant_of(i)}",
            )
            for i in range(N_REQUESTS)
        ]
        result = controller.clear_epoch(requests)
        admitted = set(result.admitted_ids)
        true_value = 0.0
        usage = 0.0
        for i in range(N_REQUESTS):
            if f"r{i}" in admitted:
                true_value += values[i]
                usage += demands[i]
                tenant_value[tenant_of(i)] += values[i] / N_EPOCHS
        epoch_welfare.append(welfare(true_value, usage))
        total_admitted += len(admitted)
        total_budget_rejections += result.rejected_tenant_budget
    return {
        "epoch_welfare": epoch_welfare,
        "mean_welfare_per_epoch": sum(epoch_welfare) / N_EPOCHS,
        "mean_admissions_per_epoch": total_admitted / N_EPOCHS,
        "mean_budget_rejections_per_epoch": total_budget_rejections / N_EPOCHS,
        "per_tenant_mean_admitted_value": tenant_value,
        "tenant_spread": max(tenant_value) - min(tenant_value),
    }


def main() -> None:
    cells: list[dict[str, Any]] = []
    for policy in POLICIES:
        arms = {name: run_arm(policy, cap) for name, cap in CAP_ARMS}
        base = arms["uncapped"]
        for name, _cap in CAP_ARMS:
            arm = arms[name]
            cell: dict[str, Any] = {
                "policy": policy,
                "cap_arm": name,
                "mean_welfare_per_epoch": arm["mean_welfare_per_epoch"],
                "mean_admissions_per_epoch": arm["mean_admissions_per_epoch"],
                "mean_budget_rejections_per_epoch": arm[
                    "mean_budget_rejections_per_epoch"
                ],
                "per_tenant_mean_admitted_value": arm[
                    "per_tenant_mean_admitted_value"
                ],
                "tenant_spread": arm["tenant_spread"],
            }
            if name != "uncapped":
                diffs = [
                    a - b
                    for a, b in zip(arm["epoch_welfare"], base["epoch_welfare"])
                ]
                cell["welfare_diff_ci"] = paired_bootstrap_ci(
                    diffs, BASE_SEED, STREAM_ID
                )
            cells.append(cell)
            ci = cell.get("welfare_diff_ci")
            ci_txt = (
                f" diff={ci['mean_diff']:+.2f} CI[{ci['ci95_lo']:+.2f},{ci['ci95_hi']:+.2f}]"
                if ci
                else ""
            )
            print(
                f"{policy}/{name}: welfare={arm['mean_welfare_per_epoch']:.2f} "
                f"adm={arm['mean_admissions_per_epoch']:.1f} "
                f"budget_rej={arm['mean_budget_rejections_per_epoch']:.2f} "
                f"spread={arm['tenant_spread']:.1f}{ci_txt}"
            )
    payload: dict[str, object] = {
        "question": "Q15 admission under per-tenant budget caps",
        "scenario": "benchmarks/SCENARIO.md section 16 (Q15), Amendment 14",
        "cells": cells,
        **provenance(),
    }
    path = write_results("externality_caps.json", payload)
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
