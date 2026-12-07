# Primitives

The `scalepan` crate is a small set of deterministic functions the benchmark harnesses share. Every function that can fail returns a `ScalepanError` (a `ValueError` in Python).

| Function | Returns | Input rules |
| :--- | :--- | :--- |
| `u01(seed)` | First output of a SplitMix64 stream seeded with `seed`, as a float in [0, 1) | Any `u64` seed |
| `SplitMix64` | A stream object for many draws from one seed (Rust only) | |
| `mean(xs)`, `median(xs)`, `iqr(xs)` | Arithmetic mean, median, and interquartile range (75th minus 25th percentile, linear interpolation) | Non-empty slice |
| `brier_loss(p, y)` | Mean of `(p_i - y_i)^2` | Same length, non-empty, probabilities in [0, 1], outcomes 0 or 1 |
| `log_loss(p, y, eps)` | Mean log loss with probabilities clipped to `[eps, 1 - eps]` | Same length, non-empty, probabilities in [0, 1], outcomes 0 or 1, finite `0 < eps < 0.5` |
| `expected_calibration_error(p, y, bins)` | Sample-weighted mean gap between each bin's mean forecast and its realized frequency, over equal-width bins | Same length, non-empty, probabilities in [0, 1], outcomes 0 or 1, `bins >= 1` |
| `exact_shapley(values, n)` | Shapley value of each of `n` players | `values` has exactly `2^n` entries in bitmask order. The crate documents `n <= 20` |
| `paired_summary(contender, baseline)` | `PairedSummary` with `n`, `mean_delta`, `median_delta`, `worst_delta`, `win_share` (Rust only) | Same length, non-empty |

## Conventions

`u01` is the draw the locked scenarios in [benchmarks/SCENARIO.md](../benchmarks/SCENARIO.md) are written in terms of, so a harness and a reader can regenerate the same latent stream from a seed.

In `exact_shapley`, `values[mask]` is the value of the coalition whose members are the set bits of `mask`. With two players, `[0.0, 3.0, 3.0, 10.0]` lists the empty coalition, player 0 alone, player 1 alone, and both, and the result `[5.0, 5.0]` splits the grand coalition's 10 evenly.

`paired_summary` treats higher as better for the contender. To compare losses, pass them negated, as the Rust quickstart does.

## Python

The Python module exports `u01`, `mean`, `median`, `iqr`, `brier_loss`, `log_loss`, `expected_calibration_error`, and `exact_shapley`. Build it from a clone:

```bash
python3 -m venv .venv
./.venv/bin/pip install maturin
./.venv/bin/maturin develop --release --manifest-path crates/scalepan-py/Cargo.toml
./.venv/bin/python examples/quickstart.py
```

The last command prints:

```text
brier A=0.0450 B=0.1600
shapley = [5.0, 5.0]
```
