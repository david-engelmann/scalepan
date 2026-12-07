# scalepan documentation

Looking for the 10-second pass/fail scorecard across all 11 libraries? See [../README.md](../README.md).

| Page | Read it for |
| :--- | :--- |
| [primitives.md](./primitives.md) | The deterministic stream, statistics, scoring rules, Shapley values, and paired summaries, with input rules |
| [../DESIGN.md](../DESIGN.md) | Why scalepan compares per decision instead of publishing one league table |
| [../benchmarks/SCENARIO.md](../benchmarks/SCENARIO.md) | The locked scenario for each comparison and its dated amendments (through Amendment 17) |
| [../benchmarks/results](../benchmarks/results) | Every result file (`25` JSON records) the README and scorecard numbers come from |
| [demo/capture.py](./demo/capture.py) | Renders a real command's stdout to an SVG, used for [../assets/demo.svg](../assets/demo.svg) |
| [../examples/README.md](../examples/README.md) | Runnable Python and Rust examples with captured outputs |
| [results.md](./results.md) | Full Q1-Q16, R1-R6, and S1-S4 pre-registered experiment logs |

The API reference is the rustdoc for the `scalepan` crate. Build it locally with `cargo doc -p scalepan --no-deps --open`.

Runnable examples live in [crates/scalepan/examples](../crates/scalepan/examples) for Rust and [examples](../examples) for Python.
