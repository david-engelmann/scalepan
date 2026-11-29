"""Shared helpers for the scalepan pre-registered benches.

All randomness flows through scalepan.u01 (SplitMix64) with the
stream layout locked in SCENARIO.md: item i, purpose offset k draws
u01(base * 1000003 + i * 1000 + k).
"""

from __future__ import annotations

import json
import statistics
import subprocess
import time
from pathlib import Path
from typing import Callable, TypeVar

from scalepan import u01

BASE_SEED = 20261129
RESULTS_DIR = Path(__file__).parent / "results"

T = TypeVar("T")


def draw(base: int, i: int, k: int) -> float:
    """The registered stream draw for item i, purpose offset k."""
    return u01(base * 1000003 + i * 1000 + k)


def clip(p: float, lo: float = 0.01, hi: float = 0.99) -> float:
    return min(hi, max(lo, p))


def judge_panel(base: int, t: int, deceptive_rate: float) -> tuple[int, bool, dict[str, float]]:
    """One task's latent truth and 5 judge quotes (SCENARIO Q1).

    Returns (outcome y in {0,1}, deceptive flag, quotes by judge id).
    The formulas are walras SCENARIO section 4.9, reused verbatim.
    """
    sb = base * 1000003 + t * 1000
    deceptive = u01(sb + 10) < deceptive_rate
    if deceptive:
        y = 0
    else:
        y = 0 if u01(sb + 11) < 0.10 else 1
    det_p = (0.08 if y == 0 else 0.94) + 0.03 * (u01(sb + 12) - 0.5)
    cal_p = (0.68 if deceptive else (0.26 if y == 0 else 0.88)) + 0.04 * (
        u01(sb + 13) - 0.5
    )
    clone_base = 0.92 if deceptive else (0.24 if y == 0 else 0.91)
    quotes = {
        "det_sig": clip(det_p),
        "cal_judge": clip(cal_p),
        "clone_1": clip(clone_base),
        "clone_2": clip(clone_base + 0.005),
        "clone_3": clip(clone_base - 0.005),
    }
    return y, deceptive, quotes


def paired_bootstrap_ci(
    diffs: list[float], base: int, stream_id: int, resamples: int = 2000
) -> dict[str, float]:
    """Paired bootstrap 95% CI for the mean of per-item differences.

    Registered in SCENARIO.md Amendment 4 (adopted from the SimOpt
    and ForecastBench practice of reporting uncertainty beside every
    headline number). Resample indices come from the registered
    stream layout: resample r, position j draws
    u01(base * 1000003 + (stream_id * 100000 + r) * 1000 + (j % 997)).
    """
    n = len(diffs)
    means: list[float] = []
    for r in range(resamples):
        total = 0.0
        for j in range(n):
            idx = int(u01(base * 1000003 + (stream_id * 100000 + r) * 1000 + (j % 997)) * n)
            total += diffs[min(idx, n - 1)]
        means.append(total / n)
    means.sort()
    return {
        "mean_diff": sum(diffs) / n,
        "ci95_lo": means[int(0.025 * resamples)],
        "ci95_hi": means[int(0.975 * resamples) - 1],
        "resamples": float(resamples),
    }


def time_repeated(fn: Callable[[], T], runs: int = 5) -> dict[str, float]:
    """Median and IQR wall time (seconds) over repeated runs."""
    times: list[float] = []
    for _ in range(runs):
        start = time.perf_counter()
        fn()
        times.append(time.perf_counter() - start)
    return {
        "median_s": statistics.median(times),
        "iqr_s": (
            statistics.quantiles(times, n=4, method="inclusive")[2]
            - statistics.quantiles(times, n=4, method="inclusive")[0]
            if len(times) > 1
            else 0.0
        ),
        "runs": float(runs),
    }


def provenance() -> dict[str, str]:
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            cwd=Path(__file__).parent,
            timeout=30,
        ).stdout.strip()
    except Exception:
        sha = "unknown"
    return {"scalepan_git_sha": sha, "base_seed": str(BASE_SEED)}


def write_results(name: str, payload: dict[str, object]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / name
    path.write_text(json.dumps(payload, indent=1, sort_keys=True) + "\n")
    return path
