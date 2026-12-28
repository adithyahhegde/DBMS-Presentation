# API reliability, scale limits and credential isolation

## Container deployment baseline

The repository includes a Docker image for the experimental API. It runs as an unprivileged UID, exposes port 8000, stores SQLite job state under `/var/lib/db-performance-lab`, and includes an HTTP health check at `/api/v1/health`. The image defaults to a 1M-row ceiling and one Uvicorn process. Mount a persistent writable volume at that data path; the image's declared Docker volume alone does not guarantee persistence on a cloud host.

The API must run as a **single instance with one process/worker**. Its in-process executor and startup recovery are not a distributed queue. Do not scale horizontally or configure multiple Uvicorn workers. The API serializes job admission and rejects a second queued/running job with HTTP 429.

See [API_DEPLOYMENT.md](API_DEPLOYMENT.md) for the container run command, required environment variables, and pre-publication checks.


This remains a single-process prototype, not a durable production queue. It is not deployed. Admission is limited to one queued/running job because the service has one in-process worker; a second submission receives HTTP 429 until the active job reaches a terminal state.

## Dataset-scale safety

The API defaults to a maximum of 1,000,000 fact-table rows per submitted job. The ceiling is exposed by `GET /api/v1/health` as `max_scale_rows`; the browser checks it before submitting a job and disables larger choices after the check.

An operator can explicitly raise the ceiling using:

```sh
DB_BENCHMARK_MAX_SCALE_ROWS=3000000
```

or, only when the target host and both already-prepared databases have been independently capacity-checked:

```sh
DB_BENCHMARK_MAX_SCALE_ROWS=5000000
```

Only 1M, 3M and 5M are accepted values. Invalid configuration fails closed. The server rejects a request above its configured ceiling even if a client bypasses the dashboard. Raising this setting is an operator assertion, not an automated storage preflight, capacity guarantee or permission to run destructive preparation. API jobs do not create or drop benchmark tables; the operator must provision the exact schema, row counts and write-probe baseline before enabling a larger scale. For the no-install public-hosted experiment, use the separate GitHub Actions 3M workflow with its evidence preflight, explicit confirmation and two live disk guards. The Actions 5M path remains disabled.


## Operation-level live progress

The API job-status endpoint combines the persisted engine-level job state with the current runner progress file for the active engine. The runner atomically replaces `jobs/<job-id>/<engine>.progress.json` after each warm-up and measured repetition. The response's `progress` object can include:

- `engine`, `workload`, `workload_index`, `workload_count`
- `phase`: `starting`, `warmup`, `warmup_complete`, `measurement`, `measurement_complete`, or `complete`
- `repetition`, `completed_measurements`, `total_measurements`
- `completed_steps`, `total_steps`, and `percent`

The browser shows the active engine, SQL operation, warm-up or measured repetition, and coarse percentage. Progress updates only between completed statements; a long SELECT/JOIN fetch cannot report row-level progress. The percentage counts warm-up and measured steps equally and is not an ETA. If the progress file is unavailable or malformed, the endpoint falls back to the persisted engine-level status. These progress records are operational status, not benchmark measurements.

## Job and credential reliability

- SQLite connections are explicitly closed; WAL mode and a bounded busy timeout are enabled. Job admission uses `BEGIN IMMEDIATE` around the active-job check and insert, preventing concurrent requests from both passing the one-job limit.
- On startup, jobs left queued/running by a previous process are marked failed with an interruption notice. They are not replayed automatically because an interrupted write test may have changed database state.
- Unexpected worker setup/execution failures and executor submission failures are persisted as failed/partial where the result store remains available.
- Timeouts become bounded job errors.
- The benchmark subprocess receives only the selected engine's mapped DB connection variables. Other engine credentials, the API bearer token, CORS settings and inherited generic DB password are removed.
- Error messages are bounded and configured passwords are redacted before persistence.

Remaining constraints: one in-process worker; SQLite single-host persistence; no crash-resume/retry, external durable queue, user accounts, quotas or public rate limiting. CI mocks runner execution and does not prove real database connectivity. Use HTTPS and persistent storage before remote access.
