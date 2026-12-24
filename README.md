# DB Performance Lab

A focused classroom companion for examining relational database performance.

## Current implementation

The project contains two separate paths:

1. A static browser dashboard that runs a deterministic illustrative simulation. Its values are not measurements and must not be cited as empirical evidence.
2. An experimental Python command-line runner that can execute predefined workloads against a real PostgreSQL or MySQL database when an operator supplies a database endpoint and credentials.

The command-line runner is not yet connected to the browser dashboard and is not hosted as a service. No empirical results are committed to this repository.

## Browser dashboard

- Compare illustrative MySQL, PostgreSQL, SQL Server and Oracle scenarios.
- Select 1M, 3M or 5M target fact-table rows.
- Select one of five tests across four categories: simple SELECT, SELECT + JOIN, COUNT/SUM, INSERT and UPDATE.
- Inspect execution-time and illustrative memory estimates.
- Export the currently displayed simulation as CSV. Each row is marked illustrative.

Open index.html in a modern browser or serve the repository folder with Python's static server.

## Real-execution CLI

See [BENCHMARK_RUNNER.md](BENCHMARK_RUNNER.md) for requirements, environment variables, commands, timing boundaries and limitations.

Supported engines in this initial runner: PostgreSQL and MySQL. It runs six statements separately (SELECT, JOIN, COUNT, SUM, INSERT, UPDATE), uses three repetitions by default, and writes measurement CSV plus environment metadata. It intentionally does not report memory because no comparable memory collection has been implemented.

Preparation is destructive and requires the explicit `--allow-destructive-prepare` acknowledgement; use only a dedicated disposable database. The runner records server/driver versions and available host metadata. It records uncontrolled cache policy rather than implying a cold-cache protocol. The runner creates a simplified synthetic customer/sales_order schema. It is not a complete reproduction of the paper's schema. Start with 1M rows and confirm available storage before attempting larger scales.

## Research scope

This is a **focused partial replication / validation exercise**, not a complete reproduction or validation of the 2025 paper:

*Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data* (2025). [Published paper](https://www.sciencedirect.com/science/article/pii/S1877050925026134), DOI: 10.1016/j.procs.2025.08.268.

See [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) for the selected workloads and controls. See [API_CONTRACTS.md](API_CONTRACTS.md) for a proposed future browser-to-backend contract; it is a design document, not an implemented API.

## Development and tests

Run the runner contract tests:

    python -m unittest discover -s tests -v

Check the command-line help:

    python -m benchmark.runner --help

Install database drivers only when connecting to a real instance:

    pip install -r benchmark/requirements.txt

Keep credentials in environment variables. Never commit passwords, connection strings or result files containing sensitive information.

## Project files

- index.html — static illustrative dashboard
- benchmark/runner.py — experimental real-execution CLI
- benchmark/requirements.txt — optional PostgreSQL and MySQL drivers
- tests/test_runner.py — runner contract tests
- BENCHMARK_SPEC.md — experiment scope and measurement definitions
- BENCHMARK_RUNNER.md — CLI setup and usage
- API_CONTRACTS.md — planned API contract
- DESIGN.md — visual direction and design review rules
- PROGRESS.md — development evidence and limitations

