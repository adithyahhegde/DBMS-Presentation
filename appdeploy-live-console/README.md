# Public live benchmark console

**Production URL:** https://db-performance-lab-live-console-4b2v93.v2.appdeploy.ai/

This folder contains the intended public source for the AppDeploy classroom console. In this repository version, the interface and status/result routes are public; no AppDeploy sign-in is required. The backend keeps the GitHub credential server-side and exposes only the fixed benchmark workflow.

**Production is not synchronized with this source.** The deployed snapshot (version `1798461718439`, checked 28 December 2026) still imports `requireAuth` in `backend/index.ts` and `auth` in `src/main.ts`; its deployed `tests/tests.json` also expects an authenticated sign-in flow. The live production URL therefore remains protected. AppDeploy currently reports this connection as a guest session, preventing the required production update.

## Deployment configuration

Live dispatch requires the encrypted AppDeploy secret `GITHUB_ACTIONS_TOKEN`. Store a fine-grained personal access token restricted to `adithyahhegde/DBMS-Presentation` with **Actions: Read and write** permission. Never place the token in frontend source, the repository, or chat.

The production AppDeploy deployment currently has no `GITHUB_ACTIONS_TOKEN` secret configured (verified 28 December 2026). Until the owner submits it through AppDeploy's secure secret-entry form, the public page can load but cannot dispatch a run or retrieve authenticated GitHub Actions status/results. This is a configuration blocker, not a benchmark measurement failure.

## Public execution controls

- One fixed 1M-row paired PostgreSQL 17 / MySQL 8.4 workflow.
- Six measured SQL statements: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE.
- One untimed warm-up and three measured repetitions per statement.
- Server-side single-active-run guard and five-minute global cooldown.
- GitHub `requested`, `waiting`, `pending`, `queued` and `in_progress` states all count as active; waiting runs cannot be bypassed by a second public request.
- No arbitrary SQL, database credentials, 3M dispatch or 5M dispatch.
- A successful result is shown only after the matching GitHub Actions run succeeds and its validated summary appears in `data/recorded-results.json`.

The backend uses a chosen-ID singleton control record and conditional updates to coordinate concurrent requests. It treats every nonterminal GitHub workflow state (`requested`, `waiting`, `pending`, `queued` and `in_progress`) as active until GitHub reports completion; this prevents a waiting run from being bypassed after the cooldown expires. The GitHub token is read only by backend code through AppDeploy secrets and is never returned to the browser.

## Measurement and claim boundary

The displayed timings are client-observed: SELECT/JOIN include complete result fetching, COUNT/SUM include scalar result fetch, and INSERT/UPDATE include commit. Memory is reported only as a whole-engine-batch peak, not per-query memory.

This is a focused partial replication / partial validation, not the paper's four-engine VM experiment. The public research dashboard remains at https://adithyahhegde.github.io/DBMS-Presentation/.
