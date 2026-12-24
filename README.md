# DB Performance Lab

An interactive classroom companion for understanding relational database performance comparisons.

## Current status

The current page is a deterministic **browser-side simulation**. The repository now defines a focused experiment scope and a planned backend contract, but no live database execution is implemented. Do not present the generated values as measurements.

## What it does

- Compare MySQL, PostgreSQL, SQL Server and Oracle in one illustrative scenario.
- Change dataset size (1M, 3M or 5M rows) and choose one of five tests across four categories: simple SELECT, SELECT + JOIN, COUNT/SUM, INSERT or UPDATE.
- Run a browser-side simulation and inspect execution-time and memory estimates.
- Read a plain-language interpretation of the selected scenario.\n- Export the currently displayed simulation rows as CSV, with metadata marking them as illustrative rather than empirical.
- See the research context and distinguish the published paper from the simulator.

## Important: simulation, not empirical evidence

The website does **not** connect to database servers. Its generated numbers are synthetic outputs from a small illustrative model. They are not measurements from the paper, and they must not be cited as empirical results. A real benchmark would require comparable schemas, data, queries, hardware, database versions, repeated runs and documented cache/warm-up conditions.

The simulator is an educational extension inspired by the benchmarking question in:

*Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data* (2025). [Published paper](https://www.sciencedirect.com/science/article/pii/S1877050925026134).

Use the paper itself for the authors' exact experiment design and findings.

## Run locally

This is a static website. Open `index.html` in a modern browser, or serve the repository folder with any static HTTP server, for example:

```bash
python -m http.server 8000
```

Then open http://localhost:8000.

## Project files

- `index.html` — simulator, controls, chart and responsive styling.
- `benchmark/runner.py` — experimental real-execution CLI for PostgreSQL and MySQL.
- `BENCHMARK_RUNNER.md` — setup, commands, timing boundaries and limitations.
- `tests/test_runner.py` — runner contract tests.
- `DESIGN.md` — product-specific visual direction and anti-slop review rules.
- `PROGRESS.md` — implementation status and next work.

## Focused benchmark scope

See [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) for the selected workloads, timing boundaries, controls, repetition plan, memory caveat and result metadata. The intended scope is a focused partial replication, not a complete validation of the paper. TRUNCATE is excluded from the main demonstration.

See [API_CONTRACTS.md](API_CONTRACTS.md) for the planned live-run API. It is a design contract only; the static site does not currently call it.

## Model assumptions and reproducibility

The current simulator is deterministic: repeating the same selection returns the same values. It uses fixed illustrative baseline values, database and operation multipliers, and dataset-size scaling factors. These assumptions are documented in the page itself. They are not derived from the paper, calibrated against vendor systems, or intended to predict production performance.

## Current scope

This first version focuses on the comparison flow: dataset size, SQL operation, four RDBMS options, simulated output chart, result table and explanation. Further iterations should improve validation, methodology transparency, test coverage and deployment.


## Interaction and failure states

The run action validates that at least two database systems are selected. It checks calculated values before rendering, announces status changes to assistive technology, and clears stale chart/table output if a calculation fails. Since the model runs locally and synchronously, it does not imitate a network request or claim that a database server is being benchmarked.
\n\n## Export\n\nThe CSV export contains only the currently displayed deterministic model output. Each row carries `result_type=illustrative_simulation`; the memory column is explicitly an illustrative estimate. It is not a raw database benchmark log and must not be combined with empirical measurements.\n