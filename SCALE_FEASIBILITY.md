# Larger-scale storage feasibility preflight

## Purpose

The preflight is a conservative evidence screen for deciding whether a separate 3M or 5M trial should be considered. It does not start a benchmark, change the default workflow, or authorize a larger run automatically.

Run from the repository root:

```bash
python scripts/assess_scale_feasibility.py --target-scale 3000000
python scripts/assess_scale_feasibility.py --target-scale 5000000 --output scale-5m-preflight.json
```

A valid assessment is printed as JSON and exits successfully even when the decision is `blocked`. Exit code 2 means the catalogue or options could not be assessed.

## Evidence required

The default screen requires at least three independent 1M paired workflow sessions. Every counted session must have, for both MySQL and PostgreSQL:

- A unique workflow run ID, a 40-character source revision and a 1M row scale.
- A non-empty exact engine version.
- The expected engine data directory and an identified Docker volume or bind mount.
- Database data-volume start/end byte observations and a consistent growth delta.
- Writable-layer start/end byte observations and a consistent growth delta.
- The explicit two-boundary-snapshot method, measurement boundary and source description.
- Host root-filesystem total, start free, minimum observed free and end free bytes, with a valid sample count and interval.
- The same root-filesystem total in both engine batches from a paired session.
- A normalized runner profile (OS/kernel, architecture, logical CPUs, host RAM rounded to MiB, runner image OS/version, workspace filesystem capacity and database-container CPU/RAM limits). Profiles must match exactly across counted sessions.

A repeated workflow ID invalidates every occurrence of that ID, even if only one duplicate has otherwise complete metadata. Repeated SQL measurements inside one workflow do not count as independent storage sessions. A run missing either engine's storage or host-disk observation is not counted.

## Screening calculation

For each engine, the preflight takes the largest observed 1M data-volume growth among eligible sessions. It estimates additional combined volume for the target scale by multiplying the sum of those per-engine growth values by the additional scale factor (2× for 3M, 4× for 5M). This is a linear screening assumption, not a measured 3M/5M footprint. A 30% reserve of the documented 14 GB guaranteed free-space baseline is retained by default. The preflight caps observed minimum free space at that guarantee; it does not treat 14 GB as the total root-filesystem size.

Writable-layer growth is validated and reported separately; it is not silently mixed into database data-volume growth. Negative data-volume growth blocks projection because it cannot safely be treated as a conservative estimate.

GitHub's public-runner reference lists 14 GB in its storage column. A GitHub runner-images maintainer clarified in issue #14405 (16 July 2026) that 14 GB is the guaranteed free disk space for Ubuntu runners; observed VM/root filesystem totals can be larger. The preflight therefore does not compare total root-filesystem bytes with 14 GB. Instead it caps observed minimum free space at the documented 14 GB guarantee, then retains the configured 30% reserve. The root filesystem remains shared infrastructure; its free space is not attributed to either database.

A result of `eligible_for_manual_trial_review` means only that the basic evidence screen passed. It does not guarantee a successful run. A separately reviewed workflow must still perform a pre-load free-space guard and abort safely if the live runner lacks headroom. A failed guard must stop before destructive data preparation.

## Current evidence (25 December 2026)

The published catalogue now contains nine paired 1M timing sessions. Workflows [#16](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51711508757), [#17](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51742578847) and [#18](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51744031925) have complete database-specific storage observations for both engines. The raw #18 artifact was downloaded and inspected; its paired summary and both scale preflight reports were also inspected.

| Run | Engine | Data-volume start | Data-volume end | Observed growth | Batch memory peak |
|---|---|---:|---:|---:|---:|
| #16 | PostgreSQL | 47,999,517 B | 460,753,437 B | 412,753,920 B | 155,? |
| #16 | MySQL | 218,306,782 B | 394,888,616 B | 176,581,834 B | 573,? |
| #17 | PostgreSQL | 48,242,369 B | 460,885,645 B | 412,643,276 B | 152,882,380 B |
| #17 | MySQL | 218,306,919 B | 378,111,537 B | 159,804,618 B | 600,834,048 B |
| #18 | PostgreSQL | 47,999,517 B | 460,922,561 B | 412,923,044 B | 152,882,380 B |
| #18 | MySQL | 218,306,796 B | 378,111,414 B | 159,804,618 B | 598,107,750 B |

Run #16's earlier memory values are preserved in its original artifact; the abbreviated values above are not used for any calculation. Batch memory is a whole-engine-batch peak, not per-query memory. Data-volume values are two-boundary observations, not peak disk use.

### Runner profile and #18 validation

Run #18's profile matches #16 and #17: GitHub-hosted Ubuntu 26 image 20261214.36.1, Linux 7.0.0-1024-azure x86_64, four logical CPUs, 15,983 MiB normalized host memory, 154,993,672,192-byte root/workspace filesystem and 2 vCPU / 8 GiB per database container. Exact engine versions remain MySQL 8.4.13 and PostgreSQL 17.12. The raw #18 artifact reports 89,463,975,936 B as the minimum shared root-filesystem free space across the two engine batches. This is host-wide headroom, not database-attributed storage.

### Current preflight result

Three independent storage-observed sessions now qualify. The automatically generated #18 preflight reports `eligible_for_manual_trial_review` for both 3M and 5M. It uses the worst observed 1M growth per engine (412,923,044 B PostgreSQL; 176,581,834 B MySQL), producing linear additional-volume screens of 1,179,009,756 B for 3M and 2,358,019,512 B for 5M. The conservative free-space basis remains capped at 14,000,000,000 B with a 4,200,000,000 B reserve. These projections are assumptions, not measured larger-scale footprints or capacity guarantees.

Only 3M is exposed as a manually dispatched trial in the guarded workflow. It requires an explicit confirmation input, a fresh preflight on main, and a point-in-time live root-filesystem free-space guard requiring the projection plus the 4.2 GB reserve. A passing guard does not guarantee completion. 5M remains unavailable for execution and requires a separate review after 3M evidence exists.

## Measurement limitations

- Data-volume size is measured with `du -sb` at two boundaries only. Temporary files created and removed between snapshots are not captured.
- Docker writable-layer size is recorded separately by the benchmark runner; its arithmetic is validated and its growth is reported separately from data-volume growth.
- Host root-filesystem free space is shared by runner images, Docker layers, workspace files and both database services.
- Linear extrapolation ignores possible nonlinear index, WAL/binlog, checkpoint, temporary-file and optimizer effects.
- A successful preflight is a review signal, not a capacity guarantee or an empirical benchmark result.

## Claim boundary

This tool supports cautious planning only. It does not add 3M or 5M results, alter the empirical catalogue, rank engines, or change the 1M-only hosted workflow. The project remains a focused partial replication of the 2025 paper.
