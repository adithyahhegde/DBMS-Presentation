# API deployment checklist

This document prepares the experimental FastAPI service for a Docker-compatible host. It does not provision a host, create databases, or deploy the API automatically.

## Runtime requirements

- One container instance and one Uvicorn process/worker only.
- HTTPS termination at the hosting platform or reverse proxy.
- A persistent writable volume mounted at `/var/lib/db-performance-lab`; this stores the SQLite job database and per-job progress/results files.
- The container's HTTP health check targets `/api/v1/health`.
- Start with the default 1,000,000-row ceiling. Do not raise it until both target databases and the host have passed a separate capacity review.
- Keep the service private or restrict access at the network layer where possible. The bearer token is a shared operator credential, not per-user authentication.

## Required server-side environment

Set these values in the hosting provider's secret/environment-variable interface. Do not commit them or place them in the static dashboard source.

| Variable | Purpose |
|---|---|
| `DB_BENCHMARK_API_TOKEN` | Long, randomly generated bearer token required for job submission, status and results |
| `DASHBOARD_ORIGINS` | Exact allowed browser origin, e.g. `https://adithyahhegde.github.io` |
| `DB_BENCHMARK_DATA_DIR` | Keep at `/var/lib/db-performance-lab` and mount persistent storage there |
| `DB_BENCHMARK_MAX_SCALE_ROWS` | Leave at `1000000` initially |
| `DB_POSTGRESQL_HOST`, `DB_POSTGRESQL_PORT`, `DB_POSTGRESQL_NAME`, `DB_POSTGRESQL_USER`, `DB_POSTGRESQL_PASSWORD` | PostgreSQL connection |
| `DB_MYSQL_HOST`, `DB_MYSQL_PORT`, `DB_MYSQL_NAME`, `DB_MYSQL_USER`, `DB_MYSQL_PASSWORD` | MySQL connection |
| `DB_BENCHMARK_JOB_TIMEOUT_SECONDS` | Optional job timeout; defaults to 7200 seconds |

The PostgreSQL and MySQL hosts must be reachable from the API container. Use dedicated benchmark accounts with only the permissions required by the predefined SELECT, INSERT and UPDATE statements. Use separate disposable benchmark databases; do not point this runner at production data.

## Build and run locally

For an operator who has Docker installed, the image can be built and run with a named volume:

```sh
docker build -t db-performance-lab-api .
docker volume create db-performance-lab-data
docker run -d --name db-performance-lab-api \
  --mount source=db-performance-lab-data,target=/var/lib/db-performance-lab \
  -p 8000:8000 \
  -e DB_BENCHMARK_API_TOKEN='REPLACE_WITH_A_LONG_RANDOM_SECRET' \
  -e DASHBOARD_ORIGINS='https://adithyahhegde.github.io' \
  db-performance-lab-api
```

Add the database connection variables through the host's secret manager. Do not paste real credentials into shell history or source control. The command above is a container smoke setup only; without database credentials and pre-prepared benchmark schemas, live submissions will be rejected or fail at connection time.

Verify health:

```sh
curl -fsS http://localhost:8000/api/v1/health
curl -fsS http://localhost:8000/api/v1/engines
```

The health endpoint confirms that the HTTP service is responding. The engines endpoint confirms driver and credential configuration only; it does not prove database connectivity. A controlled live benchmark is the only end-to-end connection check.

## Before connecting the public dashboard

1. Confirm HTTPS and the exact CORS origin.
2. Confirm persistent storage survives a container restart.
3. Confirm the API is a single instance/process and has the default 1M scale ceiling.
4. Confirm both database schemas, exact `sales_order` row counts and `write_probe` baselines are already prepared.
5. Run a controlled live job and inspect the raw results, status and error handling.
6. Only then enter the API URL and bearer token in the dashboard's live-mode configuration.

The bearer token is entered into the browser by the operator and is available to that browser session. Do not hard-code it into the public GitHub Pages bundle. Because this is a single shared token with no user accounts, quotas or public rate limiting, do not advertise the endpoint as a public multi-user service.

## Known limits

The service uses one in-process worker and SQLite persistence. It has no durable distributed queue, automatic crash recovery/replay, per-user authorization, quota system, or public rate limiting. A process restart marks queued/running jobs failed rather than replaying them, because a stopped write workload may have partially changed the target database. Memory is not measured by API live runs. These limits make this a controlled classroom prototype, not a production benchmark service.
