"""Q3 Monitoring: wald EProcess and Shiryaev-Roberts vs fixed-window
z-test on null and shifted Bernoulli slip streams.

Implements benchmarks/SCENARIO.md section 5 exactly.
Run: python benchmarks/bench_monitoring.py
Writes benchmarks/results/monitoring.json.
"""

from __future__ import annotations

import math
from typing import Any, Callable

from common import BASE_SEED, provenance, time_repeated, write_results
from scalepan import u01
from wald import EProcess, ShiryaevRobertsDetector

N_STREAMS = 200
LENGTH = 400
SHIFT_AT = 100
NULL_RATE = 0.05
SHIFT_RATE = 0.18
ALPHA = 0.05


def stream(seed: int, shifted: bool) -> list[float]:
    obs: list[float] = []
    for i in range(LENGTH):
        rate = SHIFT_RATE if (shifted and i >= SHIFT_AT) else NULL_RATE
        obs.append(1.0 if u01(seed * 1000003 + i * 1000 + 5) < rate else 0.0)
    return obs


def alarm_eprocess(obs: list[float]) -> int | None:
    proc = EProcess(
        null_mean=NULL_RATE, alpha=ALPHA, side="greater",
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


Z_BOUND = NULL_RATE + 1.96 * math.sqrt(NULL_RATE * (1 - NULL_RATE) / 50)


def alarm_ztest(obs: list[float]) -> int | None:
    for i in range(49, LENGTH):
        window = obs[i - 49 : i + 1]
        if sum(window) / 50.0 > Z_BOUND:
            return i
    return None


CONTENDERS: dict[str, Callable[[list[float]], int | None]] = {
    "eprocess": alarm_eprocess,
    "shiryaev_roberts": alarm_sr,
    "ztest": alarm_ztest,
    "never_alarm": lambda obs: None,
}


def run_regime(shifted: bool) -> dict[str, Any]:
    streams = [stream(BASE_SEED + s * 7919, shifted) for s in range(N_STREAMS)]
    out: dict[str, Any] = {}
    for name, fn in CONTENDERS.items():
        alarms = [fn(obs) for obs in streams]
        alarmed = [a for a in alarms if a is not None]
        entry: dict[str, Any] = {
            "streams": N_STREAMS,
            "alarmed": len(alarmed),
            "alarm_share": len(alarmed) / N_STREAMS,
        }
        if shifted:
            delays = [a - SHIFT_AT for a in alarmed if a >= SHIFT_AT]
            entry["mean_detection_delay"] = (
                sum(delays) / len(delays) if delays else None
            )
            entry["alarms_before_shift"] = len([a for a in alarmed if a < SHIFT_AT])
        out[name] = entry
    return out


def main() -> None:
    null = run_regime(False)
    shifted = run_regime(True)
    slack = math.sqrt(ALPHA * (1 - ALPHA) / N_STREAMS)
    timing = time_repeated(lambda: alarm_eprocess(stream(BASE_SEED, True)))
    payload: dict[str, object] = {
        "question": "Q3 monitoring",
        "scenario": "benchmarks/SCENARIO.md section 5",
        "alpha_nominal": ALPHA,
        "type_i_binomial_slack": slack,
        "null_regime": null,
        "shift_regime": shifted,
        "eprocess_timing_one_stream": timing,
        **provenance(),
    }
    path = write_results("monitoring.json", payload)
    for name in CONTENDERS:
        print(
            f"{name}: typeI={null[name]['alarm_share']:.3f} "
            f"detect_share={shifted[name]['alarm_share']:.3f} "
            f"delay={shifted[name].get('mean_detection_delay')}"
        )
    print(f"wrote {path}")


if __name__ == "__main__":
    main()
