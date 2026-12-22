<div align="center">

![scalepan, a pre-registered benchmark suite for agent economics](./assets/banner.svg)

# scalepan

**Pre-registered benchmark suite comparing agent-economics libraries against strong simple baselines on shared random streams**

[![CI](https://github.com/david-engelmann/scalepan/actions/workflows/ci.yml/badge.svg)](https://github.com/david-engelmann/scalepan/actions/workflows/ci.yml)
[![Empirical Report](https://img.shields.io/badge/report-empirical%20site-0F766E?style=flat-square)](https://david-engelmann.github.io/scalepan/)
[![Playground](https://img.shields.io/badge/wasm-playground-10B981?style=flat-square&logo=webassembly&logoColor=white)](https://david-engelmann.github.io/cambist/)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B%20(abi3)-3776AB?style=flat-square&logo=python&logoColor=white)](./crates/scalepan-py/pyproject.toml)
[![unsafe forbidden](https://img.shields.io/badge/unsafe-forbidden-10B981?style=flat-square&logo=rust)](./crates/scalepan/src/lib.rs)
[![License: MIT](https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square)](./LICENSE)

[**Empirical Report Site**](https://david-engelmann.github.io/scalepan/) · [**WASM Playground**](https://david-engelmann.github.io/cambist/) · [**Did It Work?**](#did-it-actually-work) · [**Quickstart**](#30-second-quickstart) · [**Suite**](#the-agent-economics-suite)

</div>

---

## The Problem

Most AI library benchmarks compare against weak strawmen, tune thresholds after seeing results, or hide negative runs.

`scalepan` locks every test scenario in [`benchmarks/SCENARIO.md`](./benchmarks/SCENARIO.md) *before* writing harness code, drives the real crates on identical random streams, and publishes every outcome openly: confirmed wins, narrow boundaries, zero-gain findings, and full downgrades.

## Did It Actually Work?

**Only conditionally: most advertised wins shrink, tie, or invert once tested against strong simple heuristics without synthetic baseline penalties.**

![scalepan empirical scorecard across all 11 libraries](https://raw.githubusercontent.com/david-engelmann/scalepan/main/assets/money-shot.svg)

Summary of Round v0.5 ([`SCENARIO.md`](./benchmarks/SCENARIO.md) Section 18 + Amendment 19, 5 SplitMix64 seeds `[20261129..20261204]`):

| Library | Strongest Simple Baseline | Margin (5-Seed Range) | Verdict | Key Assumption / Reality |
| :--- | :--- | :--- | :--- | :--- |
| `deror` | Plain priority queue (max-val) | **+39.45** (`+38.16` to `+41.38`) | **Win** (unlocked) | Unlocked Karma matching (`100%` fill); 25% advance locks drop fill to `59.1%` (**Loss**) |
| `kamenica` | Fixed 4-bucket telemetry | **+0.0018** (`+0.0015` to `+0.0019`) | **Win** (practical tie) | Ties aligned fixed buckets (`+0.009%`); fails against skeptical receivers (`0.000` approval) |
| `chow` | Unconditional `judge_panel` | **-277.5** (`-903.0` to `+477.6`) | **Tie** | Panel beat ladder in 10/18 cells; ladder beats `verify_all` (`human_audit`) and static cutoffs |
| `brierbook` | Follow-the-Leader | **-0.0005** no-oracle / **-0.0015** Q1 | **Tie** (no oracle) / **Loss** (Q1) | FTL won all 18/18 Q1 oracle cells; both tie on noisy no-oracle panels and beat unweighted mean |
| `walras` | IP-160 + every check (isolated) | **+127.6** (`-190.9` to `+760.9`) | **Tie** (stack) / **Loss** (IP) | IP fits 160 tasks vs Fisher 136 (-24 fair tax); stack flips 2/5 seeds without synthetic penalties |
| `harsanyi` | Prune once on workload 0 | **+0.00** exec / **-40.30** w/ cost | **Tie** (exec) / **Loss** (81-run cost) | Prune-once scores same `87.67` without repeating 81 subset calls per workload |
| `weitzman` | Cheapest-first scheduler | **+0.17** (`-32.09` to `+21.47`) | **Tie** | Downgraded on `S4` + R2 alternate 5 seeds (flips sign on 2/5 seeds) |
| `kantor` | Value-per-token greedy | **-0.015** indep / **+9.40** overlap | **Loss** (indep) / **Win** (overlap) | Needs dependencies or overlap penalties; loses/ties plain greedy on independent chunks |
| `vickrey` | Honest first-score (0% shirk) | **-2.15** honest / **+47.86** shirk | **Loss** (honest) / **Win** (strategic) | Escrow overhead hurts when vendors are honest; essential when shirking occurs |
| `wald` | Classic fixed-`p1` SPRT | **+185.3** samp vs SPRT (`-124.7` vs 10-look) | **Loss** (vs SPRT) / **Win** (vs 10-look) | Unknown-`p1` e-process uses ~6.5% more samples than fixed-`p1` SPRT, beats 10-look Bonferroni & Q3 delay |
| `pigou` | Value-sorted greedy (local cap) | **-1,675.9** (`-1,727.8` to `-1,591.6`) | **Loss** | Ties drop-overflow FIFO (`+39.9`); `0` 429s holds for any local capacity guard |

- **Want every cell?** See the live [**Empirical Report Site**](https://david-engelmann.github.io/scalepan/) or [`docs/results.md`](./docs/results.md) (Q1-Q17, R1-R6, S1-S4, and v0.5 Strong Simple Baselines).
- **Q17 stability check (`externality_stability.json`):** Elasticity at `pigou`'s S2 operating point is identically `0.0` (minimum value density `0.3467` > price peak `0.10064`), so the theory step-size arms are unmeasurable as registered while step `0.125` reproduces `624.04`/epoch.
- **Quarantine rule:** `walras`'s legacy `3.87x` welfare headline (`0` vs `32` exploits) remains permanently quarantined.
- **Traceability check:** Run `python3 scripts/build_site.py --check` to verify `site/index.html` is byte-identical to a fresh build from sealed JSONs and that headline numbers in this README match `benchmarks/results/`.

## 30-Second Quickstart

**Rust:**

```sh
git clone https://github.com/david-engelmann/scalepan
cd scalepan
cargo run -q -p scalepan --example quickstart
```

Output:

```text
brier A=0.0450 B=0.1600
paired mean delta 0.1150 over 4 items
shapley = [5.0, 5.0]
```

**Python:**

```python
from scalepan import brier_loss, exact_shapley, u01

print(u01(20261129))                        # deterministic SplitMix64 draw
print(brier_loss([0.9, 0.2], [1.0, 0.0]))   # proper score
print(exact_shapley([0.0, 3.0, 3.0, 10.0], 2))  # [5.0, 5.0]
```

<details>
<summary>Terminal session recording</summary>

![scalepan live terminal session](./assets/demo.svg)

</details>

## Install & Docs

**Rust** (`crates/scalepan`):

```toml
[dependencies]
scalepan = { git = "https://github.com/david-engelmann/scalepan" }
```

**Python 3.9+** (`crates/scalepan-py`):

```sh
python3 -m venv .venv
./.venv/bin/pip install maturin
./.venv/bin/maturin develop --release --manifest-path crates/scalepan-py/Cargo.toml
```

Run any of the 25 pre-registered benchmark harnesses (`python benchmarks/bench_*.py`) after building the suite crates into one environment (see [`benchmarks/SCENARIO.md`](./benchmarks/SCENARIO.md)).

**Documentation:**
- [Full benchmark results](./docs/results.md): Complete Q1-Q16, R1-R6, and S1-S4 tables and breakdowns
- [Locked scenarios](./benchmarks/SCENARIO.md): Written scenario specs frozen before benchmark code existed
- [Primitives guide](./docs/primitives.md): SplitMix64 streams, scoring rules, bootstrap CI, exact Shapley
- [Design philosophy](./DESIGN.md): Why pre-registration and common random numbers matter

## The Agent Economics Suite

| Library | What it does |
| :--- | :--- |
| [`chow`](https://github.com/david-engelmann/chow) | Decide when to trust, verify, or block agent actions using tiered verification thresholds and spot audits |
| [`wald`](https://github.com/david-engelmann/wald) | Early stopping for AI evals and drift monitors using anytime-valid sequential e-processes |
| [`brierbook`](https://github.com/david-engelmann/brierbook) | Aggregate AI judge scores using Brier scoring, correlation discounting, and Bayesian Truth Serum |
| [`kantor`](https://github.com/david-engelmann/kantor) | Pack high-value chunks into an LLM context budget using shadow pricing, dependency closure, and deduplication |
| [`deror`](https://github.com/david-engelmann/deror) | Schedule shared locks across AI agents using karma credits, stable matching, and deadlock cycle netting |
| [`pigou`](https://github.com/david-engelmann/pigou) | Prevent 429 retry storms across AI agent fleets using priority admission and dynamic congestion pricing |
| [`weitzman`](https://github.com/david-engelmann/weitzman) | Order model and tool calls and stop early using Weitzman's Pandora's Box reservation prices |
| [`harsanyi`](https://github.com/david-engelmann/harsanyi) | Attribute credit and prune deadweight steps in multi-agent DAGs using Shapley values |
| [`vickrey`](https://github.com/david-engelmann/vickrey) | Pick the best agent bid and verify delivery using truthful VCG auctions and refundable deposits |
| [`kamenica`](https://github.com/david-engelmann/kamenica) | Compress agent telemetry and audit misleading summaries using rational inattention and Bayesian persuasion |
| [`walras`](https://github.com/david-engelmann/walras) | Allocate shared GPU, token, and review budgets across agent teams using Fisher market equilibrium |
| [`cambist`](https://github.com/david-engelmann/cambist) | Unified v1.0.0 umbrella crate (`cargo add cambist`, `pip install cambist`), `ClearingFloor` pipeline, and [live WASM playground](https://david-engelmann.github.io/cambist/) |
| **`scalepan`** *(this repo)* | Pre-registered benchmark suite and [static empirical report site](https://david-engelmann.github.io/scalepan/) comparing agent-economics libraries against strong simple baselines on shared random streams |

## License

MIT. Copyright (c) 2026 David Engelmann. See [LICENSE](./LICENSE).
