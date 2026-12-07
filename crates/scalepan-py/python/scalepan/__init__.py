"""Deterministic benchmark primitives for Agent Economics comparisons."""

from scalepan._scalepan import (
    brier_loss,
    exact_shapley,
    expected_calibration_error,
    iqr,
    log_loss,
    mean,
    median,
    u01,
)

__version__ = "0.4.0"

__all__ = [
    "brier_loss",
    "exact_shapley",
    "expected_calibration_error",
    "iqr",
    "log_loss",
    "mean",
    "median",
    "u01",
]
