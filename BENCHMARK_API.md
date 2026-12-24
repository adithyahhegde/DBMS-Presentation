# Live benchmark API (experimental, not deployed)

This service adds authenticated asynchronous job submission and persisted status/results. It is not deployed, and no empirical results exist until a real database job completes.

## Implemented endpoints

- POST /api/v1/benchmark-jobs: validates a fixed allowlist, requires a bearer token, queues a job and returns a job ID.
- GET /api/v1/benchmark-jobs/{job_id}: returns job status and engine-level progress.
- GET /api/v1/benchmark-jobs/{job_id}/results: returns metadata and individual measurements after completion.
- GET /api/v1/engines: reports whether the Python driver and server-side credentials are configured. This does not prove connectivity.
- GET /api/v1/health: non-sensitive service health.

The API never accepts SQL from clients. It runs only the six predefined workloads through the existing CLI. Jobs are persisted in SQLite and engines run sequentially in one worker.

## Server configuration

Install dependencies:

    pip install -r benchmark/requirements.txt -r benchmark/requirements-api.txt

Set a long random DB_BENCHMARK_API_TOKEN and a persistent DB_BENCHMARK_DATA_DIR. Configure only engines actually installed and reachable:

    DB_POSTGRESQL_HOST
    DB_POSTGRESQL_PORT
    DB_POSTGRESQL_NAME
    DB_POSTGRESQL_USER
    DB_POSTGRESQL_PASSWORD

    DB_MYSQL_HOST
    DB_MYSQL_PORT
    DB_MYSQL_NAME
    DB_MYSQL_USER
    DB_MYSQL_PASSWORD

The worker maps each engine-specific configuration into the CLI connection variables only inside its subprocess. Credentials are never returned by the API. Do not expose database ports publicly. Restrict DASHBOARD_ORIGINS to exact dashboard origins and use HTTPS before public access.

Start the API:

    uvicorn benchmark.api:app --host 127.0.0.1 --port 8000

## Preconditions and limitations

1. The target database must already contain the benchmark schema and exact requested sales_order row count. The API does not invoke destructive preparation.
2. Prepare each engine only in a dedicated disposable database using BENCHMARK_RUNNER.md. The schema is simplified, not the paper's complete grocery schema.
3. Driver and credentials configuration is checked before submission; actual connectivity is checked only when the job runs.
4. Jobs run engines sequentially in one service process. This single-instance prototype is not a horizontally scalable queue.
5. Timeout defaults to two hours; set DB_BENCHMARK_JOB_TIMEOUT_SECONDS to an appropriate hard limit.
6. Execution time is client-observed. SELECT/JOIN include complete fetch; COUNT/SUM include scalar fetch; INSERT/UPDATE include commit. Memory remains unmeasured.
7. The browser dashboard now includes a live-mode client that accepts an API URL and bearer token at runtime, checks `/health` and `/engines`, submits a fixed allowlisted request, polls job progress and displays returned measurements. The token is not saved by the page. No public API deployment is configured.

## Request example

    curl -X POST http://127.0.0.1:8000/api/v1/benchmark-jobs -H "Authorization: Bearer $DB_BENCHMARK_API_TOKEN" -H "Content-Type: application/json" -d '{"mode":"live","engines":["postgresql","mysql"],"scale_rows":1000000,"workloads":["select","join","count","sum","insert","update"],"repetitions":3}'

Poll the returned status_url with the same bearer token. Results become available after status is completed, partial or failed.

## Deployment

Dockerfile builds the service, but no cloud deployment is configured. Do not expose it publicly until persistent storage, TLS, token provisioning and rotation, rate limits, job quotas, process supervision, resource limits and live database integration tests are addressed.


## Browser dashboard integration

1. Deploy the API over HTTPS and configure a bearer token.
2. Prepare both engine databases with the same simplified schema and exact requested row count; the browser cannot perform destructive preparation.
3. Select **Live database run** in the dashboard and enter the API URL and token.
4. Start a run. The page checks API health and engine configuration, submits only predefined workload IDs, polls progress and displays mean timings. COUNT and SUM are ranked separately.
5. Export individual raw measurement records as CSV.

Memory is shown as **Not measured**. A live result is a client-observed duration from the configured database driver, not an equivalent of the paper's controlled-VM memory methodology.
