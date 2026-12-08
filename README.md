<div align="center">

![scalepan, a pre-registered benchmark suite for agent economics](./assets/banner.svg)

# scalepan

**Pre-registered benchmark suite comparing agent-economics libraries against strong simple baselines on shared random streams**

[![CI](https://github.com/david-engelmann/scalepan/actions/workflows/ci.yml/badge.svg)](https://github.com/david-engelmann/scalepan/actions/workflows/ci.yml)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B%20(abi3)-3776AB?style=flat-square&logo=python&logoColor=white)](./crates/scalepan-py/pyproject.toml)
[![unsafe forbidden](https://img.shields.io/badge/unsafe-forbidden-10B981?style=flat-square&logo=rust)](./crates/scalepan/src/lib.rs)
[![License: MIT](https://img.shields.io/badge/license-MIT-F59E0B?style=flat-square)](./LICENSE)

[**The Problem**](#the-problem) · [**Did It Work?**](#did-it-actually-work) · [**Quickstart**](#30-second-quickstart) · [**Docs**](#install--docs)

</div>

---

## The Problem

Most AI library benchmarks compare against weak strawmen, tune thresholds after seeing results, or hide negative runs.

`scalepan` locks every test scenario in [`benchmarks/SCENARIO.md`](./benchmarks/SCENARIO.md) *before* writing harness code, drives the real crates on identical random streams, and publishes every outcome openly: confirmed wins, narrow boundaries, zero-gain findings, and full downgrades.

## Did It Actually Work?

**5 libraries confirmed strong wins across all seeds, 4 depend on regime/caveats, 1 works purely via ordering, and 1 was downgraded to a tie.**

![scalepan empirical scorecard across all 11 libraries](./assets/money-shot.svg)

| Library | Decision Tested | Verdict | Measured Result vs Simple Baseline (`benchmarks/results/*.json`) |
| :--- | :--- | :--- | :--- |
| `brierbook` | Combine 5 judges w/ clones | **Confirmed Win** | `0.0053` vs `0.0651` Brier loss (`0.0056` vs `0.1434` under herding, 5/5 seeds) |
| `wald` | Stop eval runs early | **Confirmed Win** | `4.0%` vs `48.5%` false alarms at 5% target (`0.5%` vs `22.5%` at 1% target) |
| `vickrey` | Prevent bid inflation | **Confirmed Win** | `0.0000` lying profit under VCG vs `+1.358/job` under 1st-price (3/3 grids) |
| `harsanyi` | Credit DAG pipeline steps | **Confirmed Win** | Matches ground truth within `2e-15` vs Leave-One-Out MSE `6.62` on convex DAGs |
| `walras` | Clear shared budgets | **Confirmed Win** | `+1,659.5` median welfare vs best static cutoff (`0` exploits across 5/5 rates) |
| `chow` | Tiered verification routing | **Win (Caveat)** | `31,088` vs `13,170` net utility (`Q2/S1`); `600`-task recalibration hurt (`Q16`) |
| `deror` | Shared lock matching | **Mixed** | `576.6` vs `478.4` unlocked (`Q10`); 25% advance locks drop fill rate to `58%` (`Q14`) |
| `kantor` | Token budget packing | **Conditional Win** | Ties density-greedy when independent (`-0.02`); wins `+15.93` on 8-way overlap (`S3`) |
| `kamenica` | Signal compression & audit | **Conditional Win** | Persuasion lifts approval `0.70` vs `0.35` if trusted; `0.00` if skeptical (`Q12`) |
| `pigou` | Congestion admission | **Partial (Ordering)** | `703.2` vs `457.6` welfare from value ordering; dynamic tolls added `0.00`; caps hurt (`Q15/S2`) |
| `weitzman` | Sequential tool search | **Downgraded (Tie)** | Ties cheapest-first on overlapping rewards (flipped sign on 2/5 alt seeds & `N=1500`) |

- **Want the full logs?** Every single per-question table (`Q1`-`Q16`, robustness `R1`-`R6`, anatomy `S1`-`S4`) is in [`docs/results.md`](./docs/results.md).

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
| **`scalepan`** *(this repo)* | Pre-registered benchmark suite comparing agent-economics libraries against strong simple baselines on shared random streams |

## License

MIT. Copyright (c) 2026 David Engelmann. See [LICENSE](./LICENSE).
