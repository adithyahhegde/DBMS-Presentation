# Run #37 — validated 1M paired benchmark

**Status:** successful real-engine GitHub Actions run; validated and published to the empirical catalogue.  
**Workflow:** [Controlled PostgreSQL and MySQL benchmark #37](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52293901128)  
**Source revision:** [f13be9bea36b439db8542d59e4e064db7a6ec111](https://github.com/adithyahhegde/DBMS-Presentation/commit/f13be9bea36b439db8542d59e4e064db7a6ec111)  
**Artifact:** [db-performance-lab-1m-52293901128](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52293901128) · artifact ID `18048919223` · SHA-256 `1dcea04ae1884c622ca724a035b93c53cd3fda721ae41c10f7906857b955b5a5` · expires 28 March 2027.

## What executed

- Dataset: 1,000,000 `sales_order` rows; 5,000 customer rows; 10,000-row write-probe baseline.
- Engines: PostgreSQL 17.12 (driver 3.3.11) and MySQL 8.4.13 (driver 9.7.0).
- Runner: GitHub-hosted Ubuntu 26 image `20261214.36.1`, x86_64, 4 logical CPUs, 15,983 MiB reported host memory.
- Both database containers had identical limits: 2 CPU cores and 8 GiB memory.
- Engines ran sequentially, MySQL first and PostgreSQL second.
- One untimed warm-up and three measured repetitions for each of six SQL statements per engine.
- All 36 measured operation repetitions passed their workload-specific validation checks.
- The workflow completed paired-summary generation, catalogue publication, 3M/5M feasibility preflight generation and artifact upload.

## Client-observed execution time

Milliseconds. Each entry shows the three measured repetitions, mean, median and within-run sample CV.

| Statement | PostgreSQL reps (ms) | Mean | Median | CV | MySQL reps (ms) | Mean | Median | CV |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Simple SELECT | 990.121, 999.160, 984.809 | 991.363 | 990.121 | 0.73% | 2,348.450, 2,353.906, 2,319.272 | 2,340.543 | 2,348.450 | 0.80% |
| SELECT + JOIN | 1,190.801, 1,176.364, 1,179.898 | 1,182.354 | 1,179.898 | 0.64% | 2,320.830, 2,253.447, 2,176.868 | 2,250.382 | 2,253.447 | 3.20% |
| COUNT | 26.872, 26.752, 25.549 | 26.391 | 26.752 | 2.77% | 75.622, 75.327, 75.650 | 75.533 | 75.622 | 0.24% |
| SUM | 82.252, 51.538, 80.517 | 71.436 | 80.517 | 24.15% | 135.697, 134.372, 133.547 | 134.539 | 134.372 | 0.81% |
| INSERT | 277.253, 246.885, 205.330 | 243.156 | 246.885 | 14.85% | 100.765, 81.708, 79.559 | 87.344 | 81.708 | 13.36% |
| UPDATE | 31.643, 31.760, 31.734 | 31.712 | 31.734 | 0.19% | 34.156, 34.136, 35.719 | 34.670 | 34.156 | 2.62% |

The project withholds a lower-mean comparison when either engine has fewer than three measured repetitions or a within-run sample CV above 10%. SELECT, JOIN, COUNT and UPDATE meet the comparison-display threshold for both engines. SUM and INSERT remain visible but do not receive a lower-mean label because one engine exceeds the threshold. This is a display reliability rule, not a significance test.

## Validation

All 36 measured repetitions passed workload-specific result-shape checks. SELECT/JOIN fetched the expected 1,000,000 rows; COUNT returned 1,000,000; SUM matched the prepared integer-cents oracle; INSERT/UPDATE verified the expected 10,000 write-probe rows. These checks are not a row-by-row content-equivalence audit.

## Resource observations

| Observation | PostgreSQL | MySQL |
|---|---:|---:|
| Peak database-container memory | 151,833,804 B | 600,519,475 B |
| Memory samples | 87 | 78 |
| Maximum observed sample gap | 2.134 s | 1.599 s |
| Database data-volume growth | 412,804,208 B | 159,804,618 B |
| Container writable-layer growth | 0 B | 0 B |
| Minimum shared-host free space during this engine batch | 89,462,284,288 B | 89,861,726,208 B |

Peak memory is the maximum observed Docker stats sample across the entire engine batch, including preparation, warm-ups and measured workloads. It is not per-query memory; transient peaks between samples may be missed. Docker's Linux CLI memory display subtracts cache. Database storage is measured at two batch boundaries only and is not peak storage. Host free space is shared runner capacity, not attributable to either database.

The host root filesystem total was 154,993,672,192 B. The lowest historical free-space observation across the fourteen qualifying sessions remains 89,432,186,880 B; run #37's own minimum shared-host free-space observation was 89,462,284,288 B.

## 3M/5M feasibility screening

The artifact's refreshed 3M preflight reports **14 independent storage-observed sessions**, one comparable runner profile, zero blockers, and a projected additional combined database data volume of **1,179,009,756 B**. The screen uses the worst historical 1M per-engine data-volume growth and a fixed **4,200,000,000 B** operational reserve. The conservative historical minimum host free-space basis is **89,432,186,880 B**.

Decision: **eligible for manual trial review only**. This does not authorize or start a 3M benchmark. A separately reviewed manual dispatch still requires explicit confirmation and both live disk guards immediately before destructive preparation. 5M remains disabled; its preflight is also only a screening projection.

## Claim boundary and limitations

This is a paired, sequential comparison on one ephemeral GitHub-hosted runner with PostgreSQL and MySQL service containers. The schema is a simplified synthetic customer/sales_order/write_probe workload, not the paper's grocery schema. Timing is client-observed: SELECT/JOIN include complete result fetch, COUNT/SUM include scalar fetch, and INSERT/UPDATE include commit. Cache state is not controlled. This is a focused partial replication/validation exercise, not a reproduction of the paper's four-engine VM experiment. Results are descriptive and do not establish a universal engine ranking.
