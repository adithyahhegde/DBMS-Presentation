# Backend API contract (planned)

**Status: design only.** The current static site has no backend and does not call these endpoints. This contract is a target for a later live benchmark implementation.

## Principles

- The server owns database credentials and predefined SQL. Never expose credentials or accept arbitrary SQL from the browser.
- Each job runs a validated workload specification and returns a durable job ID.
- The browser polls job status; long-running tests must not depend on one long-lived HTTP request.
- A result is empirical only when the backend confirms the engine connection, workload execution and persisted measurement.
- A simulation result must use a distinct result type and must never be mixed with empirical rows.

## Proposed endpoints

### POST /api/v1/benchmark-jobs

Request:

```json
{
  "mode": "live",
  "engines": ["postgresql", "mysql"],
  "scale_rows": 1000000,
  "workloads": ["select", "join", "count", "sum", "insert", "update"],
  "repetitions": 3
}
```

Validation:
- `mode` must be `live`; browser simulation remains local and separate.
- Engine IDs must be in the server-side allowlist and currently available.
- `scale_rows` must be one of 1000000, 3000000 or 5000000, subject to server capacity checks.
- Workloads must be in the fixed allowlist.
- Repetitions must be between 1 and 3 for the classroom deployment.
- The API must reject a request before creating a job if the selected combination exceeds configured resource limits.

Response: `202 Accepted` with `job_id`, `status` and `created_at`.

### GET /api/v1/benchmark-jobs/{job_id}

Returns status: `queued`, `preparing`, `running`, `completed`, `partial` or `failed`; current engine/workload/repetition; progress counters; and any user-safe error summary.

### GET /api/v1/benchmark-jobs/{job_id}/results

Returns the immutable experiment metadata and individual repetition records. Failed and skipped records remain visible with their status.

### GET /api/v1/engines

Returns allowlisted engines with availability, exact version and compatibility status. Availability must be probed, not hard-coded in the frontend.

### GET /api/v1/health

Returns API health and a non-sensitive service version. It must not disclose secrets, host paths or database connection strings.

## Result schema

Each measurement record should include `run_id`, `engine_id`, `engine_version`, `driver_version`, `scale_rows`, `workload_id`, `repetition`, `duration_ms`, `timing_boundary`, `status`, `error_code`, `started_at`, `completed_at` and `environment_id`. Memory observations, if defensible, belong in a separate typed field with source and scope metadata.

## Security and operations

- Keep database ports private; expose only the API.
- Require authentication for job creation and rate-limit submissions.
- Use server-side allowlists and parameterised statements.
- Enforce job timeouts, per-engine resource limits and cleanup in failure paths.
- Store credentials as server-side secrets; never commit them.
- Persist raw results and export metadata; do not overwrite prior experiment runs.
- Do not deploy until auth, abuse controls, resource limits and cleanup are tested.
