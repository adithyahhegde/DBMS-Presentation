# Larger-scale storage feasibility preflight

## Purpose and decision boundary

This report is a conservative evidence screen for a separately reviewed 3M trial. It does not dispatch a workflow, authorize a run automatically, or establish that 3M will fit. The 5M path remains disabled.

The workflow recomputes this assessment from `data/recorded-results.json` immediately before a manually confirmed 3M run. It then performs two live root-filesystem free-space guards: before the first engine's destructive preparation and again before the remaining engine's preparation.

## Evidence requirements

The assessor counts independent 1M paired workflow sessions only when both PostgreSQL and MySQL have complete, internally consistent database-volume boundary observations and shared-host root-filesystem observations. It validates unique workflow IDs, source revisions, exact engine versions, schema and timing-boundary signatures, three measured repetitions plus one warm-up, runner identity, container limits and storage arithmetic.

At least three independent storage-observed sessions are required. Runner identity fields must match exactly except host-memory metadata, which may vary by at most 1 MiB. Original per-run values are retained. A larger difference blocks review.

Database storage is measured with two boundary snapshots of the exact Docker data mount. These are not peak disk usage. Docker writable-layer growth is reported separately. Host root-filesystem free space is shared infrastructure and is not attributed to either database.

## Current catalogue snapshot

Current catalogue: 13 paired 1M timing sessions; 7 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28). Latest successful paired run: #28 (workflow run ID 51802603803).

The seven storage-observed sessions use PostgreSQL 17.12 and MySQL 8.4.13. The runner profile is otherwise comparable, with host-memory readings spanning 15,982–15,983 MiB under the 1 MiB tolerance.

The largest observed 1M database-volume growth per engine across those sessions is:

| Engine | Worst observed growth |
|---|---:|
| PostgreSQL | 412,923,044 B |
| MySQL | 176,581,834 B |
| Combined | 589,504,878 B |

## Screening projection

The calculation multiplies each engine's worst observed 1M data-volume growth by the additional row-scale factor. It is a linear screening assumption, not a measured larger-scale footprint.

| Target | Projected additional combined data volume |
|---|---:|
| 3M | 1,179,009,756 B |
| 5M | 2,358,019,512 B |

The screen uses the lowest observed root-filesystem free-space value across qualifying sessions as its historical basis. It retains a fixed 4,200,000,000-byte operational reserve. GitHub documents 14 GB SSD capacity for standard public Linux runners; that is storage capacity, not a guarantee of 14 GB free space. The live workflow guard separately requires projected growth for the remaining engine or engines plus the same reserve to fit within the currently observed root free space.

A result of `eligible_for_manual_trial_review` means only that the historical evidence screen passed. It is not a capacity guarantee. The runner may have less free space at dispatch time, and database growth may be nonlinear.

## Current decision

**Not currently reviewable — the previous report is superseded and must be regenerated.**

The run #28 assessment was generated under the superseded 14 GB free-space assumption and must not be used to authorize a trial. Regenerate the report with the corrected assessor and inspect its actual decision; the 3M projection remains a linear estimate, not a measured footprint. This does not mean a 3M experiment has run.

No 3M empirical result is currently published. The workflow requires the operator to choose 3M, explicitly confirm the disposable database preparation, and dispatch on `main`. Both live guard reports are retained in the resulting artifact. A failed guard stops the workflow before the corresponding destructive preparation.

5M is not an execution option. Do not infer its feasibility from the linear projection.

## Limitations

- Two-boundary `du -sb` snapshots do not capture transient files created and removed between snapshots.
- Docker writable-layer growth is separate from database-volume growth.
- Host free space is shared by the runner image, workspace, Docker layers and both database services.
- Linear scaling ignores nonlinear index, WAL/binlog, checkpoint, temporary-file and query-plan effects.
- The database-container memory metric is a whole-engine-batch peak, not per-query memory.
- A passing preflight is a review signal, not a benchmark result or capacity guarantee.

This remains a focused partial replication / partial validation exercise. The preflight supports cautious planning only; it does not rank engines or validate the original paper's conclusions.
