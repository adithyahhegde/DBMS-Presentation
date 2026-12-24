# API reliability and credential isolation

This remains a single-process prototype, not a durable production queue.

- SQLite connections are explicitly closed; WAL mode and a bounded busy timeout are enabled.
- On startup, jobs left queued/running by a previous process are marked failed with an interruption notice. They are not replayed automatically because an interrupted write test may have changed database state.
- Unexpected worker setup/execution failures and executor submission failures are persisted as failed/partial where the result store remains available.
- Timeouts become bounded job errors.
- The benchmark subprocess receives only the selected engine's mapped DB connection variables. Other engine credentials, the API bearer token, CORS settings and inherited generic DB password are removed.
- Error messages are bounded and configured passwords are redacted before persistence.

Remaining constraints: one in-process worker; SQLite single-host persistence; no crash-resume/retry, external durable queue, user accounts, quotas or public rate limiting. The API is not deployed. CI mocks runner execution and does not prove real database connectivity. Use HTTPS and persistent storage before remote access.
