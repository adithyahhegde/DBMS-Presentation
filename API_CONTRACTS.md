# Backend API contract

**Implementation status:** an experimental FastAPI service is implemented in [benchmark/api.py](benchmark/api.py). It provides the endpoints below, but is not deployed and the static browser dashboard does not call it yet. See [BENCHMARK_API.md](BENCHMARK_API.md) for setup and security constraints.

## Endpoints

- GET /api/v1/health — non-sensitive service health.
- GET /api/v1/engines — PostgreSQL/MySQL driver and credential configuration probe. This does not prove database connectivity.
- POST /api/v1/benchmark-jobs — authenticated job submission; returns HTTP 202 and a job ID.
- GET /api/v1/benchmark-jobs/{job_id} — status and engine-level progress.
- GET /api/v1/benchmark-jobs/{job_id}/results — persisted metadata and measurement records after completion.

## Request contract

The API accepts only mode=live, two distinct allowlisted engines (PostgreSQL and MySQL), a scale of 1M/3M/5M sales_order rows, one or more allowlisted workload IDs, 1–3 repetitions and a bounded write batch. Unknown fields such as arbitrary SQL are rejected.

## Provenance

- Browser simulation rows: result_type=illustrative_simulation.
- Runner/API measurements: result_type=empirical_client_observation, only after the worker successfully executes the predefined SQL and persists its output.
- Failed engines are retained as a partial/failed job status; successful engine records are not silently discarded.
- Memory observations remain null because no comparable measurement implementation exists.

## Operational constraints

The service uses one in-process worker and SQLite persistence. It is a single-instance prototype, not a distributed queue. Database credentials are server-side engine-specific environment variables. The API requires a bearer token for job submission and result/status retrieval. Configure exact CORS origins, HTTPS, persistent storage, rate limits, token rotation, quotas, process supervision and resource limits before any public deployment. API jobs do not create or reset benchmark tables.
