# Changelog

## 0.1.0 (2026-11-29)

- Initial release of the comparison and benchmarking suite for the
  Agent Economics repos.
- `DESIGN.md`: the comparison deep dive (problem-class taxonomy,
  comparable subset, metric claims and limits).
- `benchmarks/SCENARIO.md`: pre-registered v0.1 scenario set, locked
  before harness code.
- Pure Rust core primitives: SplitMix64 `u01`, mean / median / IQR,
  Brier and log loss, expected calibration error, exact Shapley,
  paired-difference summaries, with a thin PyO3 wrapper.
- Four pre-registered benches (aggregation, verification, monitoring,
  search) driving brierbook, chow, wald, and weitzman against their
  strongest registered baselines, results in
  `benchmarks/results/*.json`.
