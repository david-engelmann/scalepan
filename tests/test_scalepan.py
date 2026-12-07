"""Python tests for the scalepan primitives."""

import math

import pytest

from scalepan import (
    brier_loss,
    exact_shapley,
    expected_calibration_error,
    iqr,
    log_loss,
    mean,
    median,
    u01,
)


def test_u01_deterministic_and_in_range() -> None:
    for seed in (0, 1, 42, 20261129):
        v = u01(seed)
        assert 0.0 <= v < 1.0
        assert v == u01(seed)
    assert u01(1) != u01(2)


def test_mean_median_iqr() -> None:
    xs = [1.0, 2.0, 3.0, 4.0]
    assert mean(xs) == 2.5
    assert median(xs) == 2.5
    assert iqr(xs) == pytest.approx(1.5)


def test_empty_inputs_raise() -> None:
    with pytest.raises(ValueError):
        mean([])
    with pytest.raises(ValueError):
        brier_loss([], [])


def test_brier_perfect_and_worst() -> None:
    y = [1.0, 0.0]
    assert brier_loss([1.0, 0.0], y) == 0.0
    assert brier_loss([0.0, 1.0], y) == 1.0


def test_brier_rejects_bad_probability_and_mismatch() -> None:
    with pytest.raises(ValueError):
        brier_loss([1.5, 0.0], [1.0, 0.0])
    with pytest.raises(ValueError):
        brier_loss([0.5], [1.0, 0.0])


def test_log_loss_small_for_confident_correct() -> None:
    assert log_loss([1.0, 0.0], [1.0, 0.0], 1e-6) < 1e-5


def test_ece_zero_when_calibrated() -> None:
    p = [0.5] * 100
    y = [1.0] * 50 + [0.0] * 50
    assert expected_calibration_error(p, y, 10) < 1e-12


def test_shapley_symmetric_game() -> None:
    phi = exact_shapley([0.0, 3.0, 3.0, 10.0], 2)
    assert phi == pytest.approx([5.0, 5.0])
    assert sum(phi) == pytest.approx(10.0)


def test_shapley_dummy_player() -> None:
    phi = exact_shapley([0.0, 4.0, 0.0, 4.0], 2)
    assert phi[0] == pytest.approx(4.0)
    assert phi[1] == pytest.approx(0.0)


def test_shapley_rejects_wrong_table_size() -> None:
    with pytest.raises(ValueError):
        exact_shapley([0.0, 1.0], 2)


def test_u01_stream_spread() -> None:
    vals = [u01(1000 + i) for i in range(200)]
    assert 0.35 < sum(vals) / len(vals) < 0.65
    assert not math.isnan(sum(vals))


def test_log_loss_rejects_bad_eps() -> None:
    for eps in (0.0, 0.5, 0.9, float("nan")):
        with pytest.raises(ValueError):
            log_loss([0.5], [1.0], eps)


def test_ece_rejects_non_binary_outcomes() -> None:
    for y in (0.5, -1.0, float("nan")):
        with pytest.raises(ValueError):
            expected_calibration_error([0.5], [y], 10)


def test_shapley_rejects_excessive_n() -> None:
    for n in (21, 64):
        with pytest.raises(ValueError):
            exact_shapley([], n)

def test_version() -> None:
    import scalepan
    assert isinstance(scalepan.__version__, str)
    assert scalepan.__version__ == "0.4.0"
