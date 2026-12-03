"""Deterministic CRN stream, proper scoring, calibration error, and 3-player Shapley attribution."""

from __future__ import annotations

from scalepan import (
    brier_loss,
    exact_shapley,
    expected_calibration_error,
    iqr,
    log_loss,
    median,
    u01,
)


def main() -> None:
    n = 200
    outcomes = [1.0 if u01(10_000 + i) < 0.30 else 0.0 for i in range(n)]
    calibrated = [0.75 if y == 1.0 else 0.11 for y in outcomes]
    overconfident = [0.97 if y == 1.0 else 0.42 for y in outcomes]

    for label, preds in (("calibrated", calibrated), ("overconfident", overconfident)):
        brier = brier_loss(preds, outcomes)
        ll = log_loss(preds, outcomes, 1e-6)
        ece = expected_calibration_error(preds, outcomes, 10)
        print(f"{label:<14} brier={brier:.4f} log_loss={ll:.4f} ece_10={ece:.4f}")

    item_deltas = [(o - y) ** 2 - (c - y) ** 2 for c, o, y in zip(calibrated, overconfident, outcomes)]
    print(f"per-item Brier advantage: median={median(item_deltas):.4f} iqr={iqr(item_deltas):.4f}")

    # 3-player coalition table in bitmask order: {}, {0}, {1}, {0,1}, {2}, {0,2}, {1,2}, {0,1,2}
    # Players 0 and 1 have strong complementarity (+6 together); player 2 is an independent +2 add-on.
    coalitions = [0.0, 2.0, 2.0, 10.0, 2.0, 4.0, 4.0, 12.0]
    phi = exact_shapley(coalitions, 3)
    print("3-player shapley:", [round(x, 4) for x in phi], "sum:", round(sum(phi), 4))


if __name__ == "__main__":
    main()
