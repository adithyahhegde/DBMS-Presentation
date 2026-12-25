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

The published catalogue contains eight paired 1M timing sessions. Workflows [#16](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51711508757) and [#17](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51742578847) are the first two with complete database-specific storage observations for both engines. Both used PostgreSQL 17.12 and MySQL 8.4.13, three measured repetitions and one untimed warm-up.

| Run | Engine | Data-volume start | Data-volume end | Observed growth |
|---|---|---:|---:|---:|
| #16 | PostgreSQL | 47,999,517 B | 460,753,437 B | 412,753,920 B |
| #16 | MySQL | 218,306,782 B | 394,888,616 B | 176,581,834 B |
| #17 | PostgreSQL | 48,242,369 B | 460,885,645 B | 412,643,276 B |
| #17 | MySQL | 218,306,919 B | 378,111,537 B | 159,804,618 B |

These are database data-volume boundary observations from the exact Docker data mounts. They are not peak disk measurements. Writable-layer growth was zero in both engines for both runs and remains reported separately.

### Runner environment comparability

The raw artifacts for both #16 and #17 were inspected. Their stable runner profiles match: Linux 7.0.0-1024-azure x86_64, four logical CPUs, Ubuntu 26 image 20261214.36.1, 15,983 MiB host RAM (normalized to the nearest MiB), 154,993,672,192-byte workspace filesystem and identical per-container limits of 2 vCPU / 8 GiB. The 8 KiB difference in raw host-memory byte observations between runs is below the 1 MiB profile resolution; no other profile field differs. The two catalogue records were backfilled from the corresponding raw metadata files, not inferred from the dashboard.

Run #17's new runner diagnostic artifact further identifies the root and workspace as the same ext4 mount, source /dev/sda1, with a 154,993,672,192-byte filesystem. lsblk reports a 161,061,273,600-byte virtual disk named /dev/sda (model "Virtual Disk"). At diagnostic capture, root free space was 90,035,752,960 bytes. The diagnostic was captured before data preparation and is infrastructure context, not database-attributed storage or a performance metric.

GitHub's standard public runner reference lists 14 GB SSD, and a runner-images maintainer states that at least 14 GB free is guaranteed; actual VM disk allocation/free space may be larger and can vary. The observed ~155 GB filesystem total is therefore not compared directly with the 14 GB free-space guarantee. The preflight caps the observed minimum free space at 14 GB and retains a 30% reserve, leaving a conservative screening headroom of 9.8 GB.

### Screening projection from the two storage-observed sessions

The largest observed per-engine 1M data-volume growth is 412,753,920 B for PostgreSQL and 176,581,834 B for MySQL. Their combined worst observed growth is 589,335,754 B per 1M rows.

| Target | Linear projected additional combined volume | Conservative usable headroom |
|---|---:|---:|
| 3M | 1,178,671,508 B | 9,800,000,000 B |
| 5M | 2,357,343,016 B | 9,800,000,000 B |

The projections are below the screening headroom, but they are not measured footprints and ignore nonlinear index, WAL/binlog, checkpoint, temporary-file and query-plan effects. The evidence gate still requires three independent storage-observed sessions with matching runner profiles. Only two currently qualify, so both targets remain blocked pending a third comparable 1M run.

## Measurement limitations

- Data-volume size is measured with `du -sb` at two boundaries only. Temporary files created and removed between snapshots are not captured.
- Docker writable-layer size is recorded separately by the benchmark runner; its arithmetic is validated and its growth is reported separately from data-volume growth.
- Host root-filesystem free space is shared by runner images, Docker layers, workspace files and both database services.
- Linear extrapolation ignores possible nonlinear index, WAL/binlog, checkpoint, temporary-file and optimizer effects.
- A successful preflight is a review signal, not a capacity guarantee or an empirical benchmark result.

## Latest catalogue state — run #26 (25 December 2026)

The latest successful main-branch 1M workflow is [run #26](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51772138369). Its raw artifact (ID `17843985029`) was downloaded and inspected. The catalogue contains eleven paired 1M timing sessions. Five independent sessions (#16, #17, #18, #25 and #26) have complete database-specific storage observations and matching engine versions and methodology.

The run #26 artifact records PostgreSQL 17.12 and MySQL 8.4.13. Its observed data-volume growth is 412,832,932 B for PostgreSQL and 176,581,834 B for MySQL. The run #26 raw memory observations are 152,253,235 B for PostgreSQL and 601,463,193 B for MySQL. These are peak database-container memory observations across each entire engine batch, including preparation and warm-ups; they are not per-query memory measurements.

The run #26 preflight initially reported five storage-observed sessions but two exact runner-profile signatures because host_memory_mib was 15,982 for #26 and 15,983 for the other four. All other profile fields matched. The follow-up implementation preserves the raw readings but permits a maximum 1 MiB host-memory range for comparability. Differences above 1 MiB still block; OS/kernel, architecture, runner image/version, CPU count, root/workspace filesystem capacity and container limits remain exact-match checks.

The updated regression suite checks the actual current catalogue and requires one comparable runner profile with no blockers. Its CI evidence must be complete before the PR is merged. A passing assessment is still only eligibility for manual review. It does not dispatch a 3M experiment or guarantee capacity. The manual 3M workflow still requires explicit confirmation and both live disk guards.

## Claim boundary

This tool supports cautious planning only. It does not add 3M or 5M results or rank engines. The manual 3M path is separate from the 1M catalogue and must pass a fresh evidence preflight plus live disk checks before each engine. 5M remains unavailable for execution. The project remains a focused partial replication of the 2025 paper.


## Latest inspected main-branch evidence — run #27 (25 December 2026)

The latest successful main-branch 1M workflow is [run #27](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51794925356). Its raw artifact (ID `17852940142`, SHA-256 `c0dbd4ee4bb51bca8ad585071fcbcb02a47f06714047d266e674d66f98ab4149`) was downloaded and inspected. The catalogue contains twelve paired 1M timing sessions; six sessions have complete database-specific storage observations (#16, #17, #18, #25, #26 and #27).

Run #27 used PostgreSQL 17.12 and MySQL 8.4.13. Database data-volume growth was 412,832,932 B for PostgreSQL and 159,804,618 B for MySQL. Whole-engine-batch peak container memory was 152,882,380 B for PostgreSQL and 597,583,462 B for MySQL. These memory values include preparation, warm-up and all measured operations; they are not per-query measurements. Writable-layer growth was zero for both engines.

The generated 3M preflight reports six independent storage-observed sessions, one comparable runner profile, a 15,982–15,983 MiB host-memory range under the 1 MiB tolerance, zero blockers and a linear projected additional combined data-volume of 1,179,009,756 B. The 5M projection is 2,358,019,512 B. Both are eligible for manual review only; neither is a measured larger-scale footprint or capacity guarantee. No 3M run has been dispatched.


## Latest successful main-branch experiment — run #28 (25 December 2026)

[Run #28](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51802603803) completed successfully on the merged PR #14 revision. Its raw artifact (ID `17854653884`, SHA-256 `ce29cbd15e0feb1a85d2009db9523c148df98e0fd38b2997dd91855a02fc3d8f`) was downloaded and inspected. The published catalogue now contains thirteen paired 1M timing sessions; seven sessions (#16, #17, #18, #25, #26, #27 and #28) have complete paired database-specific storage observations.

The run used PostgreSQL 17.12 first and MySQL 8.4.13 second, with three measured repetitions per statement. Mean client-observed timings (ms) were:

| Operation | PostgreSQL | MySQL |
|---|---:|---:|
| SELECT | 694.934 | 1,825.119 |
| JOIN | 806.246 | 1,719.621 |
| COUNT | 34.569 | 60.416 |
| SUM | 60.384 | 112.108 |
| INSERT | 335.483 | 68.487 |
| UPDATE | 30.073 | 41.294 |

This is one paired run, not a universal engine ranking. Several repetitions were variable: PostgreSQL COUNT CV 39.00%, SUM 27.10% and INSERT 44.84%; MySQL UPDATE CV 35.48%. Retain those spreads when interpreting the means.

Whole-engine-batch peak container memory was 155,608,678 B for PostgreSQL and 600,100,044 B for MySQL. The measurement covers the entire engine batch, including preparation and warm-up; it is not per-query memory. Database-volume growth was 412,737,536 B for PostgreSQL and 159,804,618 B for MySQL; writable-layer growth was zero for both. These are two-boundary data-volume observations, not peak storage usage.

The generated 3M preflight reports seven independent storage-observed sessions, one comparable runner profile, host-memory range [15,982, 15,983] MiB within the 1 MiB tolerance, zero blockers and a 1,179,009,756 B linear additional-volume projection. The 5M projection is 2,358,019,512 B. Both remain manual-review eligibility only; 5M execution remains disabled. No 3M run was dispatched.
