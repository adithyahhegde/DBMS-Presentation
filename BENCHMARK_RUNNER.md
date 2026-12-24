# Real benchmark runner (experimental)

A command-line harness now executes predefined workloads against PostgreSQL or MySQL. It runs against databases you control; it is not a hosted service and the static dashboard does not call it.

## Requirements

- Python 3.10+
- A reachable PostgreSQL or MySQL instance and a dedicated disposable database
- Install drivers with: pip install -r benchmark/requirements.txt
- Set DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD as environment variables. Never commit credentials.

## Prepare and run

PostgreSQL:
    python -m benchmark.runner --engine postgresql --scale 1000000 --prepare
    python -m benchmark.runner --engine postgresql --scale 1000000

MySQL (set DB_PORT=3306):
    python -m benchmark.runner --engine mysql --scale 1000000 --prepare
    python -m benchmark.runner --engine mysql --scale 1000000

Preparation drops and recreates customer, sales_order and write_probe, then generates deterministic synthetic orders outside timed intervals. Use separate databases per engine. Start with 1M; 3M/5M are opt-in and require capacity checks.

Six statements are measured separately: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. SELECT/JOIN include complete result fetching in batches; COUNT/SUM include result retrieval; writes include commit. Write reset and correctness verification are outside the timed interval. Writes use a dedicated 10,000-row probe table.

## Output and limitations

- CSV measurements and a companion JSON metadata file are written to the output path.
- Successful database-driver executions are labelled empirical_client_observation.
- Memory is null: no defensible comparable memory collection is implemented.
- Single client; no concurrency test. Schema is a simplified logical workload, not a full reproduction of the paper's grocery schema.
- Runs on different hosts or resource configurations must not be combined into a direct ranking.
- The runner is not connected to the browser dashboard and is not deployed as a public API.

This is an initial real-execution milestone, not full validation of the paper. No measurements are included in the repository.
