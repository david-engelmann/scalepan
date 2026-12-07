# scalepan examples

Each Python example runs against the bindings built as in the README's [Python section](../README.md#install--docs). Run one with `python examples/<name>.py`.

| Example | What it shows |
| :--- | :--- |
| [quickstart.py](./quickstart.py) | Deterministic `u01` draw, `brier_loss` on two forecasters, and `exact_shapley` on a two-player game |
| [scoring_and_calibration.py](./scoring_and_calibration.py) | 200-item common-random-number stream comparing a calibrated forecaster against an overconfident one on `brier_loss`, `log_loss`, `expected_calibration_error`, per-item `median`/`iqr`, and 3-player `exact_shapley` |

The Rust example is [crates/scalepan/examples/quickstart.rs](../crates/scalepan/examples/quickstart.rs).

## Scoring, calibration, and 3-player Shapley

```sh
python examples/scoring_and_calibration.py
```

Output:

```text
calibrated     brier=0.0239 log_loss=0.1568 ece_10=0.1429
overconfident  brier=0.1352 log_loss=0.4239 ece_10=0.3284
per-item Brier advantage: median=0.1643 iqr=0.0000
3-player shapley: [5.0, 5.0, 2.0] sum: 12.0
```

Both forecasters rank positive outcomes above negative ones, so raw accuracy cannot separate them cleanly, while `brier_loss`, `log_loss`, and 10-bin `expected_calibration_error` penalize the overconfident forecaster's `0.97` / `0.42` probabilities. In the 3-player coalition game (`{0, 1}` worth 10 vs 2 alone, player `2` adding an independent +2), `exact_shapley` splits the synergy evenly (`[5.0, 5.0, 2.0]`) and sums to the grand coalition value `12.0`.
