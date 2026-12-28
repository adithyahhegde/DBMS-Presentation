# Run #36 — validated 1M paired benchmark

**Status:** successful real-engine Actions run; validated and published to the empirical catalogue.  
**Workflow:** [Controlled PostgreSQL and MySQL benchmark #36](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52241964192)  
**Source revision:** [4084314dc624a56bdb3da9e1f684cd892a212c81](https://github.com/adithyahhegde/DBMS-Presentation/commit/4084314dc624a56bdb3da9e1f684cd892a212c81)  
**Catalogue publication:** [52364a308eefacac085942931a3760a757ba7e7e](https://github.com/adithyahhegde/DBMS-Presentation/commit/52364a308eefacac085942931a3760a757ba7e7e)  
**Artifact:** [db-performance-lab-1m-52241964192](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52241964192) · artifact ID `18028756234` · SHA-256 `a228f5e93a0af3901f12040821db96dd05d3b03df7ff59032b0aa4dfa1cfec9e` · expires 28 March 2027.

## What executed

- Dataset: 1,000,000 `sales_order` rows; 5,000 customer rows; 10,000-row write-probe baseline.
- Engines: PostgreSQL 17.12 (driver 3.3.11) and MySQL 8.4.13 (driver 9.7.0).
- Runner: GitHub-hosted Ubuntu 26 image `20261214.36.1`, x86_64, 4 logical CPUs, 15,983 MiB reported host memory.
- Both database containers had identical limits: 2 CPU cores and 8 GiB memory. Engines ran sequentially, PostgreSQL then MySQL.
- One untimed warm-up and three measured repetitions for each of six SQL statements per engine.
- All 36 measured operation repetitions passed operation-level validation.
- The workflow completed validation, paired-summary generation, catalogue publication, scale preflight generation and artifact upload.

## Client-observed execution time

Milliseconds; values are the three measured repetitions. Mean, median and within-run sample CV are calculated from those three values.

| Category / statement | PostgreSQL repetitions (ms) | Mean | Median | CV | MySQL repetitions (ms) | Mean | Median | CV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Simple SELECT | 511.440, 544.819, 510.216 | 522.158 | 511.440 | 3.76% | 1,340.968, 1,392.778, 1,348.583 | 1,360.776 | 1,348.583 | 2.06% |
| SELECT + JOIN | 624.506, 559.542, 552.066 | 578.705 | 559.542 | 6.88% | 1,256.972, 1,278.397, 1,280.736 | 1,272.035 | 1,278.397 | 1.03% |
| COUNT | 20.314, 24.696, 24.902 | 23.304 | 24.696 | 11.12% | 49.263, 48.330, 48.788 | 48.794 | 48.788 | 0.96% |
| SUM | 31.751, 31.293, 55.845 | 39.630 | 31.751 | 35.44% | 76.915, 75.881, 75.945 | 76.247 | 75.945 | 0.76% |
| INSERT | 124.428, 124.853, 115.525 | 121.602 | 124.428 | 4.33% | 50.720, 79.632, 49.758 | 60.037 | 50.720 | 28.28% |
| UPDATE | 21.249, 19.877, 19.686 | 20.271 | 19.877 | 4.21% | 21.498, 21.048, 35.399 | 25.982 | 21.498 | 31.40% |

The dashboard's project-specific comparison display rule requires three repetitions and CV ≤ 10% for both engines. Only SELECT and JOIN meet that rule on both sides in this run. The remaining four statements still display their observed means, medians and CVs, but should not receive a comparative winner label. This threshold is a presentation rule, not a statistical significance test.

### Timing boundaries

- SELECT and JOIN: client-observed elapsed time includes complete result fetching.
- COUNT and SUM: includes scalar result retrieval.
- INSERT and UPDATE: includes transaction commit.
- Connections are already open; connection setup is excluded.
- One untimed warm-up is run per operation. Cache state is not controlled; warm-up is not a cold-cache guarantee.
- `ANALYZE` / `ANALYZE TABLE` occurs after loading and outside measured query timings.

## Correctness evidence

For each engine and each of the three measured repetitions:

- SELECT and JOIN fetched exactly 1,000,000 rows.
- COUNT returned exactly 1,000,000.
- SUM matched the prepared-data integer-cents oracle: `124,922,461,960` cents.
- INSERT and UPDATE each verified 10,000 marked write rows.

All checks passed: 6 statements × 3 repetitions × 2 engines = 36 passing measured operation validations. This checks the selected result shape, aggregate oracle and write counts; it is not a row-by-row equivalence audit.

## Memory observations

Memory is a whole-engine-batch observation, not a per-query metric.

| Engine | Peak observed Docker memory | Container limit | Samples | Observed span | Mean interval (span ÷ gaps) | Min gap | Max gap |
|---|---:|---:|---:|---:|---:|---:|---:|
| PostgreSQL | 151,728,947 B (144.7 MiB) | 8 GiB | 45 | 23.563 s | 0.535 s | 0.499 s | 2.064 s |
| MySQL | 604,084,633 B (576.0 MiB) | 8 GiB | 49 | 25.557 s | 0.532 s | 0.499 s | 2.058 s |

The persistent stream produced substantially more observations over a shorter span than run #33's one-shot polling (16 samples over 30.067 s for PostgreSQL; 18 over 34.077 s for MySQL). However, the maximum observed gaps remain about 2.06 seconds. Streaming improved average observation density but did not guarantee a one-second maximum gap. The reported peak is the maximum captured Docker CLI sample; transient peaks between observations may be missed. On Linux, Docker CLI memory usage subtracts cache. These are not raw cgroup totals.

## Storage and host headroom

Database data-volume growth, measured with two boundary snapshots around each full engine batch:

| Engine | Volume growth |
|---|---:|
| PostgreSQL | 412,708,812 B |
| MySQL | 176,581,834 B |

The runner root filesystem had 154,993,672,192 B total capacity. Minimum shared root-filesystem free space observed across the two engine batches was 89,432,186,880 B. Host free space is shared infrastructure, not database-attributable consumption. Boundary volume growth is not a transient peak measurement.

## Larger-scale preflight

The run artifact's 3M preflight counted 13 independent storage-observed sessions, one comparable runner profile, zero screening blockers and a linear projected additional combined data-volume requirement of 1,179,009,756 B. Its decision is `eligible_for_manual_trial_review`.

This is only a review signal. It does not start or automatically authorize a 3M run; the separately confirmed manual dispatch and both live disk guards remain mandatory. The 5M preflight is also only a screening projection; the 5M execution path remains disabled. No larger-scale benchmark was run here.

## Interpretation boundary

This is one paired 1M run on a shared ephemeral hosted runner. The three within-run repetitions are not three independent experiment sessions. PostgreSQL and MySQL ran sequentially with equal container ceilings, but engine defaults and cache state differ. The schema is a simplified synthetic customer/sales_order/write_probe schema; SELECT and JOIN include ordering by `order_id`. This is not the paper's four-engine, dedicated-VM experiment.

The results support only a descriptive comparison of these six client-observed statements on PostgreSQL 17.12 and MySQL 8.4.13 under this particular hosted-runner configuration. They do not establish a universal fastest engine, production readiness, statistical significance, or validation of the paper's conclusions.

The project remains a **focused partial replication / partial validation**. See [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md), [REPLICATION_MATRIX.md](REPLICATION_MATRIX.md), [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) and [SCALE_FEASIBILITY.md](SCALE_FEASIBILITY.md) for the full methodology and deviations.
