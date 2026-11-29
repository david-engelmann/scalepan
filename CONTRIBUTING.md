# Contributing

scalepan follows the Agent Economics suite's house rules:

- Two-crate workspace: a pure Rust core (only `serde` and `thiserror`,
  `forbid(unsafe_code)`) and a thin PyO3 wrapper.
- Every stochastic routine takes an explicit `u64` seed (SplitMix64).
- Benchmarks are pre-registered in `benchmarks/SCENARIO.md` before
  harness code changes; amendments are dated and regenerate all
  results. Every number in the README traces to
  `benchmarks/results/*.json`.
- Run the full gate set before committing: `cargo fmt --check`,
  clippy with `-D warnings`, rustdoc with `-D warnings`,
  `cargo test --workspace`, the Rust and Python quickstarts,
  `maturin develop --release`, `maturin sdist`,
  `mypy.stubtest scalepan`, `mypy --strict benchmarks/ tests/`, and
  `pytest`.
- Commits are atomic, fast-forward only, never force-pushed, and carry
  a Signed-off-by trailer for David Engelmann.
- No publishing to crates.io or PyPI without David's explicit
  Phase 4 word.
