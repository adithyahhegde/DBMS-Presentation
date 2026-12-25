# Guarded 3M trial procedure

## Current status

Run #18 completed the third independent 1M paired session with database-volume observations for both PostgreSQL and MySQL. The automatically generated 3M preflight is `eligible_for_manual_trial_review`. This is a screening result, not proof that 3M will complete.

The normal push-triggered workflow remains 1M. A 3M run is available only through a deliberate manual dispatch on `main`.

## Operator procedure

1. Open Actions → Controlled PostgreSQL and MySQL benchmark → Run workflow.
2. Select `3m`.
3. Review the current `SCALE_FEASIBILITY.md` and latest 3M preflight artifact.
4. Set the explicit confirmation checkbox only after reviewing the evidence.
5. Start the workflow and inspect the `live-scale-guard.json` artifact before interpreting any run result.

The workflow rejects 3M if it is not a `workflow_dispatch` on `main`, if the confirmation input is false, or if the fresh preflight is not eligible.

## Live disk guard

Immediately before applying the database resource ceilings and before destructive database preparation, the workflow:

- Recomputes the 3M preflight from the current published catalogue.
- Reads current free bytes on the runner root filesystem with `shutil.disk_usage("/")`.
- Requires free space at least equal to the preflight's projected additional combined database data volume plus a 4,200,000,000-byte reserve.
- Writes a JSON decision record to `results/live-scale-guard.json`.
- Rechecks free space immediately before each engine's preparation. The first check accounts for both engines; after the first engine completes, the second check projects only the remaining engine's data-volume growth plus the same reserve.
- Writes per-engine guard records to `results/live-scale-guard-[engine].json`.
- Stops before that engine's destructive preparation if any check fails.

The guard is a point-in-time check. Disk usage can change after the check, and the projection is linear. Neither guarantees completion. The benchmark's normal per-engine memory, host-disk and database-volume sampling continues during execution.

## Result handling

A successful 3M run produces the same per-repetition CSV, engine metadata, resource JSON and paired summary as a 1M run. The artifact name includes `3m`.

3M results are deliberately not published into `data/recorded-results.json`. The dashboard's current empirical catalogue and cross-session cohort remain 1M-only; combining scales would be methodologically misleading. The raw 3M artifact is the evidence source for a separate review.

5M is not exposed in the workflow dispatch and is not enabled by this procedure. It requires a separate decision after examining actual 3M storage, memory, disk-headroom and completion evidence.

## Failure interpretation

- Missing confirmation or wrong branch/event: no benchmark preparation starts.
- Preflight blocked or stale/incompatible evidence: no benchmark preparation starts.
- Live free space below projected volume plus reserve: no benchmark preparation starts.
- Engine failure, timeout, row-count mismatch or paired-summary validation failure: the artifact may contain partial diagnostic files, but no successful paired result is claimed.
- A passing guard is not a capacity guarantee and does not authorize 5M.

## Research claim boundary

The project remains a focused partial replication / partial validation exercise. A 3M run would add one scale observation for two engines on a shared GitHub-hosted runner; it would not reproduce the paper's four-engine VM experiment or validate its general conclusions.
