# Changelog

## Unreleased

- Static empirical report site (`scripts/build_site.py`, `site/`, `.github/workflows/pages.yml`) generated directly from all sealed `benchmarks/results/*.json` artifacts, with `--check` mode validating byte identity and README number traceability in CI.
- Suite hygiene: added `deny.toml`, linked `cambist v1.0.0` + live WASM playground, cited Q17 `externality_stability.json`, and decoupled `macos` from blocking GitHub Release creation in `release.yml`.
- Launch-readiness packaging & polish: `crates/scalepan/LICENSE` for clean `.crate` archives, Python package `__version__`, live CI badge in `README.md`, automated GitHub Release artifact upload in `release.yml`, Rust `# Quickstart` doc-test coverage.

- Validated `log_loss` (`eps` finite in `(0, 0.5)`), `expected_calibration_error` (binary `{0, 1}` outcomes), and `exact_shapley` (`n <= 20` guard before bitshift); switched `median`/`iqr` sorting to `f64::total_cmp`; added `crates/scalepan/tests/phase1_oracles.rs` and Python validation tests.

## 0.4.0 (2026-12-02)

- **Q16 (`bench_verification_calibrated.py`, `verification_calibrated.json`):** Executed the locked section 17 pre-registered benchmark on `chow 0.5.0`'s `LadderPolicy.evaluate_frontier_in_environment` (Amendment 17 refresh-trigger build, zero changes to section 17's locked scenario or verdict rules). Reports the mild case as mixed across the five alternate seeds (`-+---`, adding nothing measurable at 600 calibration tasks) and the severe case as a net cost across all five alternate seeds (`-----`, `+67.4` on the base seed), explained by 95% credible-bound conservatism on ~109 bad calibration items lowering the top `Verify(lint) -> Trust` cutoff into Q2's uncalibrated `[0.80, 0.99]` deceptive posterior band.
- **Q14 (`bench_allocation_locks.py`) & Q15 (`bench_externality_caps.py`):** Pre-registered advance-lock (`deror 0.4.0`) and per-tenant budget-cap (`pigou 0.4.0`) benchmarks and distributional welfare splits.
- **v0.3 Anatomy (`S1-S4`) & v0.2 Robustness (`R1-R6`):** Ladder deceptive-rate decomposition, closed-loop `pigou` `observe_epoch`, `kantor` overlap dose-response boundary, final 1,500-episode Q4 search parity confirmation, and paired-bootstrap uncertainty intervals across Q1-Q13.
- Upgraded `scalepan-py` to `pyo3 0.30.1` (`abi3-py39`), added storefront documentation (`docs/`), terminal capture, and suite visual assets (`assets/`).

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
