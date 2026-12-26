# Paper-to-lab replication matrix

**Claim boundary:** this project is a focused partial replication / partial validation exercise. It is not a reproduction of the paper's complete experiment and cannot validate the paper's four-engine conclusions.

This matrix separates what the 2025 article reports from what this repository actually executes. It is intended to be read alongside [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md), [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) and the [recorded run catalogue](data/recorded-results.json).

## Method comparison

| Dimension | 2025 paper reports | This lab implements | Consequence for interpretation |
|---|---|---|---|
| Database engines | MySQL 8.0.37, PostgreSQL 13.0, SQL Server 2019 Update 30, Oracle Database 19c | PostgreSQL 17.12 and MySQL 8.4.13 in the latest recorded cohort | Two engines only; no inference about SQL Server or Oracle and no direct reproduction of the paper's versions. |
| Execution environment | Oracle VirtualBox 7.0.14; separate database VMs with 2 CPU cores, 8 GB RAM and 60 GB storage; host described as Windows 11 with Core i9-12900H, 16 GB RAM and NVMe storage | Sequential PostgreSQL/MySQL service containers on one ephemeral GitHub-hosted Ubuntu runner; each container capped at 2 vCPU and 8 GiB RAM. The host is shared infrastructure and its free disk space is sampled during the run. | Same-host constrained comparison, not four isolated VMs. Runner image, storage, operating system and topology differ from the article. |
| Dataset and schema | Faker-generated grocery/invoice schema in Third Normal Form. The article reports eight tables, including 5,000,000 sales_order rows and 13,550,551 sales_order_detail rows; product_image varies by tested scale. | Simplified synthetic customer / sales_order / write_probe schema. The selected fact-table target is sales_order; write_probe is a separate prepared target for write tests. | Different schema, relationships, data distribution and write path. Equal fact-table row count does not make the datasets equivalent. |
| Scale points | 1M, 2M, 3M, 4M and 5M records, with table-specific counts | Automatic empirical runs at 1M. 3M is a manual trial only after evidence preflight, explicit confirmation and two live disk guards. No 3M empirical run is published. 5M remains disabled. | The scale sweep is incomplete. Do not draw a scaling trend from the 1M cohort or linear preflight projections. |
| Workload set | Eight described operations: basic SELECT; one LEFT JOIN; two LEFT JOINs; COUNT; grouped SUM; stored-procedure INSERT; stored-procedure UPDATE; stored-procedure TRUNCATE | Six timed statements grouped into four categories: SELECT; one LEFT JOIN; COUNT; ungrouped SUM; INSERT; UPDATE. TRUNCATE and the second JOIN are excluded. | Selected operations are representative but not equivalent to all paper workloads. COUNT and SUM, and INSERT and UPDATE, remain separately reported. |
| Write procedure | INSERT, UPDATE and TRUNCATE use stored procedures over product_image | INSERT and UPDATE act on a dedicated prepared write_probe table with a fixed 10,000-row batch; reset and correctness verification are outside the timed interval. | Different table, mechanism and transaction pattern. Write timings must not be described as stored-procedure replication. |
| Repetitions and cache | Three executions per query. The paper describes restarting the Python process between runs and calls this a cold start; it does not establish a database-server restart or verified buffer/OS cache flush. | One untimed warm-up plus three measured repetitions per statement. Database and OS cache state is not controlled or purged. | Repetition count matches, but run protocol and cache conditions do not. Warm-up results are excluded from measured timings. |
| Timing boundary | Article limitations say response time includes connection establishment, query execution and result handling. | Client-observed elapsed time measured around each statement on an already-open connection. SELECT/JOIN include complete result fetch; COUNT/SUM include scalar fetch; INSERT/UPDATE include commit. | Timing boundaries differ, especially connection establishment. These numbers are not directly comparable to the paper's response times. |
| Memory | The article reports memory consumption, but the accessible methods do not identify the exact API, process attribution, sampling interval, units or per-query attribution procedure. | One-second-sampled Docker-reported database-container peak across the entire engine batch, including preparation, warm-up and all measured statements. The runner also records host free-space and database-volume boundary observations separately. | Batch memory is contextual, not per-query memory. Host disk and database-volume observations are capacity evidence, not memory or query-performance metrics. The article's memory method cannot be reproduced from the published description available here. |
| Concurrency and workload realism | One client connection; all VMs/tests on one physical host; host-only networking | One benchmark client, sequential engine batches, no concurrent-user or mixed-load test | Results describe this single-client controlled workload only; they do not establish production capacity or multi-user performance. |
| Other comparisons | The article includes an RDBMS cost comparison | Cost is out of scope | No licensing or total-cost conclusion is supported by this lab. |

## What the current evidence can support

- The controlled workflow has executed actual SQL against PostgreSQL and MySQL containers; the browser's illustrative simulator is a separate teaching model and is not empirical evidence.
- The published catalogue currently contains **17 paired 1M timing sessions**, of which **11 have storage observations for both engines**. The latest published paired run is #32 (workflow run ID [51978184350](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51978184350)).
- Each latest-run engine/workload summary contains three measured repetitions. Repetitions inside one workflow are not independent sessions.
- The dashboard withholds a lower-mean comparison when either engine's within-run sample CV exceeds the project's 10% display threshold. This is a conservative project display rule, not a paper rule or statistical significance test.
- Batch memory is reported separately from per-statement execution times. It must not be interpreted as memory consumed by a particular SQL statement.
- The 3M preflight is eligible for manual trial review only. It is not a measured 3M result, a capacity guarantee or automatic authorization. The 5M path remains disabled.

## Explicit non-claims

This lab does not claim to:
- reproduce the paper's four database engines, versions, VM layout, grocery dataset, complete query set or scale sweep;
- match the paper's timing or memory instrumentation;
- establish a universal fastest RDBMS, production readiness, concurrency capacity or a statistically significant winner;
- validate the original paper's conclusions.

## Benchmark reporting principles applied

The interface keeps workload definition, environment, run provenance, raw repetitions, spread and errors visible rather than presenting a single winner. This follows general benchmark guidance to keep compared environments and client capacity consistent, repeat runs, and choose metrics for the stated question ([Google Cloud database benchmarking guidance](https://cloud.google.com/blog/products/databases/advice-for-testing-your-database-performance-on-google-cloud); [Grafana database observability](https://grafana.com/docs/grafana-cloud/observe-and-act/monitor-infrastructure/database-observability/monitor/)). This small classroom study does not add throughput, concurrency or tail-latency metrics because those are outside the agreed scope and are not currently measured.

## Source

Kurniadi, Vivian Agatha Andrea, Jerry Panjaya and Kenny Jingga (2025), *Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data*, Procedia Computer Science 269, 150–160. [Publisher full text](https://www.sciencedirect.com/science/article/pii/S1877050925026134), [DOI: 10.1016/j.procs.2025.08.268](https://doi.org/10.1016/j.procs.2025.08.268). Article methods were reviewed on 26 December 2026; detailed extracted facts and limits are recorded in [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md).


## Repetition count and run-duration limitation

Three measured repetitions per statement are retained because they are the agreed classroom protocol and make the six-operation comparison reproducible at a manageable cost. They should not be mistaken for a sustained benchmark. The official PostgreSQL `pgbench` guidance warns against trusting tests that run for only a few seconds and recommends runs lasting at least a few minutes, with longer runs sometimes needed for reproducibility ([PostgreSQL pgbench good practices](https://www.postgresql.org/docs/19/pgbench.html)). This lab's short, fixed-operation timings therefore remain exploratory, particularly for fast COUNT/SUM and write statements. The dashboard's CV gate is a presentation safeguard, not a substitute for longer runs, additional repetitions or independent sessions. No concurrency or throughput claim follows from this protocol.
