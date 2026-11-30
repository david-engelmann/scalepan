"""R4 Monitoring frontier: Type-I and delay across alpha and
shift size for the e-process, Shiryaev-Roberts, and peeking z-test.

Implements benchmarks/SCENARIO.md section 13 (R4) as clarified by
Amendment 11. Run: python benchmarks/bench_robust_r4.py
Writes benchmarks/results/robust_r4.json.
"""

from __future__ import annotations

import math
from typing import Any

from common import BASE_SEED, provenance, write_results
from scalepan import u01
from wald import EProcess, ShiryaevRobertsDetector

N_STREAMS = 200
LENGTH = 400
SHIFT_AT = 100
NULL_RATE = 0.05
ALPHAS = [0.01, 0.05, 0.10]
SHIFT_RATES = [0.13, 0.18]
Z_QUANTILE = {0.01: 2.326, 0.05: 1.96, 0.10: 1.645}


def stream(seed: int, shift_rate: float | None) -> list[float]:
    obs: list[float] = []
    for i in range(LENGTH):
        rate = shift_rate if (shift_rate is not None and i >= SHIFT_AT) else NULL_RATE
        obs.append(1.0 if u01(seed * 1000003 + i * 1000 + 5) < rate else 0.0)
    return obs


def alarm_eprocess(obs: list[float], alpha: float) -> int | None:
    proc = EProcess(
        null_mean=NULL_RATE, alpha=alpha, side="greater",
        strategy="ons", cs_grid_size=0,
    )
    for i, v in enumerate(obs):
        if proc.update(v).rejected:
            return i
    return None


def alarm_sr(obs: list[float]) -> int | None:
    det = ShiryaevRobertsDetector(
        null_mean=NULL_RATE, threshold=500.0, side="greater", strategy="ons"
    )
    for i, v in enumerate(obs):
        if det.update(v).alarm:
            return i
    return None


def alarm_ztest(obs: list[float], alpha: float) -> int | None:
    bound = NULL_RATE + Z_QUANTILE[alpha] * math.sqrt(NULL_RATE * (1 - NULL_RATE) / 50)
    for i in range(49, LENGTH):
        if sum(obs[i - 49 : i + 1]) / 50.0 > bound:
            return i
    return None


def main() -> None:
    cells: list[dict[str, Any]] = []
    null_streams = [stream(BASE_SEED + s * 7919, None) for s in range(N_STREAMS)]
    for alpha in ALPHAS:
        cell: dict[str, Any] = {"alpha": alpha}
        ep = [alarm_eprocess(o, alpha) for o in null_streams]
        zt = [alarm_ztest(o, alpha) for o in null_streams]
        cell["type_i"] = {
            "eprocess": sum(a is not None for a in ep) / N_STREAMS,
            "ztest": sum(a is not None for a in zt) / N_STREAMS,
        }
        cell["shift"] = {}
        for rate in SHIFT_RATES:
            shifted = [stream(BASE_SEED + s * 7919, rate) for s in range(N_STREAMS)]
            entry: dict[str, Any] = {}
            for name, alarms in [
                ("eprocess", [alarm_eprocess(o, alpha) for o in shifted]),
                ("shiryaev_roberts", [alarm_sr(o) for o in shifted]),
                ("ztest", [alarm_ztest(o, alpha) for o in shifted]),
            ]:
                delays = [a - SHIFT_AT for a in alarms if a is not None and a >= SHIFT_AT]
                entry[name] = {
                    "detection_share": len(delays) / N_STREAMS,
                    "mean_delay": (sum(delays) / len(delays)) if delays else None,
                }
            cell["shift"][str(rate)] = entry
        cells.append(cell)
    payload: dict[str, object] = {
        "question": "R4 monitoring frontier",
        "scenario": "benchmarks/SCENARIO.md section 13 (R4), Amendment 11",
        "cells": cells,
        **provenance(),
    }
    path = write_results("robust_r4.json", payload)
    for c in cells:
        print(
            f"alpha={c['alpha']}: typeI eprocess={c['type_i']['eprocess']:.3f} "
            f"ztest={c['type_i']['ztest']:.3f}"
        )
        for rate, entry in c["shift"].items():
            print(
                f"  shift={rate}: "
                + " ".join(
                    f"{n} det={e['detection_share']:.2f} delay={e['mean_delay']}"
                    for n, e in entry.items()
                )
            )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
