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

A repeated workflow ID invalidates every occurrence of that ID, even if only one duplicate has otherwise complete metadata. Repeated SQL measurements inside one workflow do not count as independent storage sessions. A run missing either engine's storage or host-disk observation is not counted.

## Screening calculation

For each engine, the preflight takes the largest observed 1M data-volume growth among eligible sessions. It estimates additional combined volume for the target scale by multiplying the sum of those per-engine growth values by the additional scale factor (2× for 3M, 4× for 5M). This is a linear screening assumption, not a measured 3M/5M footprint. A 30% reserve of the documented 14 GB guaranteed free-space baseline is retained by default. The preflight caps observed minimum free space at that guarantee; it does not treat 14 GB as the total root-filesystem size.

Writable-layer growth is validated and reported separately; it is not silently mixed into database data-volume growth. Negative data-volume growth blocks projection because it cannot safely be treated as a conservative estimate.

GitHub's public-runner reference lists 14 GB in its storage column. A GitHub runner-images maintainer clarified in issue #14405 (16 July 2026) that 14 GB is the guaranteed free disk space for Ubuntu runners; observed VM/root filesystem totals can be larger. The preflight therefore does not compare total root-filesystem bytes with 14 GB. Instead it caps observed minimum free space at the documented 14 GB guarantee, then retains the configured 30% reserve. The root filesystem remains shared infrastructure; its free space is not attributed to either database.

A result of `eligible_for_manual_trial_review` means only that the basic evidence screen passed. It does not guarantee a successful run. A separately reviewed workflow must still perform a pre-load free-space guard and abort safely if the live runner lacks headroom. A failed guard must stop before destructive data preparation.

## Current evidence (25 December 2026)

Workflow [#16](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51711508757) is the first published run with database-specific storage observations. It completed real PostgreSQL 17.12 and MySQL 8.4.13 1M runs with three measured repetitions and one warm-up.

| Engine | Data-volume start | Data-volume end | Observed growth |
|---|---:|---:|---:|
| PostgreSQL | 47,999,517 B | 460,753,437 B | 412,753,920 B |
| MySQL | 218,306,782 B | 394,888,616 B | 176,581,834 B |

The host root filesystem total recorded in both engine batches was 154,993,672,192 B. Minimum free space was 89,624,342,528 B during the PostgreSQL batch and 89,447,645,184 B during the MySQL batch.

These are real boundary observations from one paired session. They are not peak disk measurements. The current catalogue has seven empirical 1M timing sessions, but only one session with database-specific storage observations. The default three-session evidence requirement is therefore not met.

Workflow #16 reports a root filesystem total of 154,993,672,192 bytes and minimum free space of 89,447,645,184 bytes. This is not directly comparable to the 14 GB guaranteed-free-space figure: the root total is the mounted filesystem size, while 14 GB is the conservative free-space guarantee. New benchmark artifacts include a separate runner filesystem diagnostic (findmnt, df and lsblk) so backing mount and block-device topology can be inspected. The diagnostic is not yet part of the published catalogue or preflight evidence count.

**Current decision: 3M and 5M remain blocked.** The preliminary linear projections from this single observation are not sufficient evidence and must not be presented as measured larger-scale requirements.

## Measurement limitations

- Data-volume size is measured with `du -sb` at two boundaries only. Temporary files created and removed between snapshots are not captured.
- Docker writable-layer size is recorded separately by the benchmark runner; its arithmetic is validated and its growth is reported separately from data-volume growth.
- Host root-filesystem free space is shared by runner images, Docker layers, workspace files and both database services.
- Linear extrapolation ignores possible nonlinear index, WAL/binlog, checkpoint, temporary-file and optimizer effects.
- A successful preflight is a review signal, not a capacity guarantee or an empirical benchmark result.

## Claim boundary

This tool supports cautious planning only. It does not add 3M or 5M results, alter the empirical catalogue, rank engines, or change the 1M-only hosted workflow. The project remains a focused partial replication of the 2025 paper.
