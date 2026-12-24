# Real benchmark runner (experimental)

A command-line harness executes predefined workloads against PostgreSQL or MySQL. It runs against databases you control; it is not a hosted service.

## Requirements

- Python 3.10+
- A reachable PostgreSQL or MySQL instance and a dedicated disposable database
- Install drivers with: pip install -r benchmark/requirements.txt
- For direct CLI use, set DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD.

## Prepare and run

PostgreSQL:

    python -m benchmark.runner --engine postgresql --scale 1000000 --prepare --allow-destructive-prepare
    python -m benchmark.runner --engine postgresql --scale 1000000

MySQL (set DB_PORT=3306):

    python -m benchmark.runner --engine mysql --scale 1000000 --prepare --allow-destructive-prepare
    python -m benchmark.runner --engine mysql --scale 1000000

Preparation is destructive: it drops and recreates customer, sales_order and write_probe. Use only a dedicated disposable database. Start at 1M; 3M/5M require capacity checks.

## Workloads and timing

Six statements are measured separately: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. SELECT/JOIN include complete result fetching in batches; COUNT/SUM include result retrieval; writes include commit. Write reset and correctness verification are outside the timed interval. Writes use a dedicated write_probe table.

## Output and limitations

- CSV measurements and a companion JSON metadata file are written to the output path.
- Successful executions are labelled empirical_client_observation.
- Memory is null: no defensible comparable memory collection is implemented.
- Single client; no concurrency test. Schema is simplified, not a full reproduction of the paper's grocery schema.
- Runs on different hosts or resource configurations must not be combined into a direct ranking.
- Cache state is uncontrolled. Three repetitions do not imply a controlled cold-cache experiment.
- SELECT/JOIN include ORDER BY order_id; this affects the measured query plan and is documented.
- Preparation requires --allow-destructive-prepare as an explicit acknowledgement.

## API

For server-side asynchronous jobs, use [BENCHMARK_API.md](BENCHMARK_API.md). The API uses engine-specific variables (DB_POSTGRESQL_* and DB_MYSQL_*), maps them to the CLI's standard DB_* variables in each worker subprocess, and does not expose credentials. API jobs require pre-created tables and never invoke destructive preparation.

This is an initial real-execution milestone, not full validation of the paper. No measurements are included in the repository.
