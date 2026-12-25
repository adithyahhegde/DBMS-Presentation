# Focused benchmark specification

## Purpose and claim boundary

This project is a **focused partial replication / validation exercise**, not a complete reproduction of the 2025 paper. It selects a small set of representative operations to make the research question demonstrable in a short classroom presentation.

The browser dashboard has an illustrative model and an optional live API mode. The API can execute against operator-provided PostgreSQL/MySQL databases, but it is not deployed. A separate GitHub Actions workflow provides real paired-engine execution at 1M and a manually confirmed, evidence-gated 3M path on ephemeral service containers. The 3M path has not yet produced an empirical run. Do not treat the illustrative model as evidence or the hosted run as a reproduction of the paper.

Reference: *Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data* (2025), [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1877050925026134), DOI: 10.1016/j.procs.2025.08.268.

## Selected workload scope

Four categories, represented by five concrete tests:

| Category | Test | Purpose |
|---|---|---|
| Read | Simple SELECT | Baseline scan/read workload |
| Relational | SELECT + JOIN | Join processing across related tables |
| Analytical | COUNT and SUM | Aggregation over a large fact table |
| Write | INSERT | Insert a prepared batch of rows |
| Write | UPDATE | Update a deterministic subset of existing rows |

TRUNCATE is excluded from the main demonstration. It measures a table-maintenance operation and is not needed to communicate the core read, join, aggregate and write comparison.

### Logical query intent

The eventual implementation must keep equivalent logical work across engines. Use a normalised grocery-store schema with a large `sales_order` fact table and related `customer` records.

1. **Simple SELECT:** read a fixed, documented set of columns from `sales_order`. Record whether the full result set is transferred to the client; do not compare a server-only execution time in one engine with client-fetch time in another.
2. **JOIN:** left join `sales_order` to `customer` using the same key and select the same output columns in every engine.
3. **COUNT:** count rows in `sales_order`.
4. **SUM:** calculate the sum of `sales_amount` over `sales_order`. COUNT and SUM are two statements within the analytical category and must be reported separately, not silently combined into one timing.
5. **INSERT:** insert a prepared batch with the same row count and value distribution into a dedicated target table.
6. **UPDATE:** update the same deterministic fraction of rows using an indexed predicate and identical changed values.

The precise SQL, column types, nullability, constraints, indexes and row-generation rules must be version-controlled before real runs begin. Vendor-specific syntax is acceptable only when its logical semantics and work are equivalent and the variation is documented.

## Scale and repetition

- Proposed scale selector: 1M, 3M and 5M `sales_order` rows.
- These are target scales, not a claim that all related tables contain the same number of rows.
- Publish exact row counts for every table in each run's metadata.
- Perform one untimed warm-up and three measured repetitions per engine, workload and scale where resources permit. Warm-ups are excluded from exported measurements.
- Automatic hosted runs remain 1M. A manual 3M trial is separately gated by the published three-session storage preflight, explicit operator confirmation and live free-space checks before each engine. 5M remains disabled.
- Generate and load data outside the timed interval.
- Randomise or rotate engine order between repetitions when possible to reduce systematic order effects.
- Report every repetition and the arithmetic mean; also retain median and spread where available. Never hide failed or timed-out runs.

For the five query tests plus separate COUNT and SUM statements, the final measured statement count is six: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. At 3 scales × 3 repetitions this is 54 timed statements per engine.

## Measurement contract

### Primary metric

**Execution time (milliseconds)**. Define the timing boundary once and apply it consistently. For SELECT and JOIN, choose either server execution only or execution plus complete result fetch; for a classroom comparison of application-facing work, execution plus fetch is preferable, provided all drivers fetch the same result volume and the report states this. For COUNT and SUM, include statement completion and result retrieval. For INSERT and UPDATE, include transaction commit.

Do not compare values measured with different timing boundaries.

### Memory

The CLI and remote API do not measure memory. The GitHub Actions paired-engine workflow additionally records a **database-container peak working-set observation** using `docker stats` once per second. The metric is the maximum reported container memory usage during the entire engine batch, including data preparation, warm-ups and all measured workloads. On Linux, Docker CLI memory usage subtracts cache from total memory. The workflow records the sample count, interval and container memory limit in a separate resource JSON file and in run metadata.

This is a run-level resource metric, not a per-query measurement. It must not be copied into each workload row or used to claim that one SQL statement consumed that amount of memory. Because it spans the entire batch, it is contextual evidence for the constrained two-engine run, not a per-workload memory ranking. Do not compare it with PostgreSQL planner memory, MySQL Performance Schema allocations or remote API results as though they measured the same thing.

### Controls

- Same host/VM, CPU and memory limits, storage class and OS for all engines in a comparison.
- Record engine edition and exact version, driver version, OS/kernel, CPU architecture, allocated CPU/RAM, storage, filesystem and configuration.
- Same schema, data values, constraints and indexes.
- Same client implementation, connection policy, parameter values and fetch behaviour.
- Define cold/warm cache policy; do not mix the two. Record warm-up runs separately from measured repetitions.
- Run sequentially on a constrained host, with a documented cleanup/reset between write tests.
- Use parameterised, predefined queries only; never accept arbitrary SQL from a public browser client.

## Write-test isolation

Prepare the insert batch before timing. Reset the target table to a known baseline outside the timed interval. Time the INSERT and commit, then verify inserted row count. For UPDATE, restore the same baseline before each repetition, time UPDATE plus commit, and verify the affected row count and resulting values. Cleanup and verification are not part of the timed interval, but their procedures must be documented.

## Result record

Every run should retain:

- run ID, timestamp, source revision and experiment-spec version;
- engine name, edition, version and driver version;
- host and resource configuration;
- scale and exact per-table row counts;
- workload ID, exact SQL text or canonical query ID, bind parameters and index/schema revision;
- repetition number, timing boundary, execution duration, status and error;
- memory observation only when its source and scope are explicit.

Export raw run records as CSV/JSON. The UI must derive charts and summaries from those records, never from hard-coded winner labels.

## Feasibility and honest reporting

A four-engine comparison is valid only if the compared runs use sufficiently equivalent conditions. If SQL Server or another engine must run on a different host/architecture, report it as a separate, non-direct comparison rather than placing its time in the same winner ranking. If an engine cannot run within the free infrastructure limits, mark it unavailable; do not substitute simulated values.

A partial run with fewer engines, smaller scales or fewer repetitions can still be useful if the deviations are explicit. It does not validate the paper's complete set of conclusions.


## Implementation deviations from the 2025 paper

- The runner/API support PostgreSQL and MySQL only; SQL Server and Oracle are not implemented.
- The runner uses a simplified `customer` / `sales_order` / `write_probe` schema, not the paper's grocery schema with sales-order detail, payment, cashier, product, supplier and product-image tables.
- Its JOIN is one LEFT JOIN from `sales_order` to `customer`; the paper also tests two LEFT JOINs.
- Its SUM is ungrouped over `sales_order.sales_amount`, not grouped over `sales_order_detail` by receipt number.
- INSERT and UPDATE use a prepared `write_probe` batch, not the paper's stored-procedure operations against `product_image`.
- It uses 1M, 3M and 5M scales, not every 1M increment from 1M to 5M.
- It uses client-side timing with full fetch/commit boundaries, not the paper's process-restart cold-start procedure.
- The direct CLI and optional API do not collect memory. The hosted Actions workflow records Docker-reported peak database-container memory once per second across the entire engine batch, including preparation and warm-ups. This is a run-level contextual metric, not per-query memory and not directly equivalent to the paper's query-level memory measurement.
- As of main-branch run #25 (25 December 2026), ten validated 1M paired PostgreSQL/MySQL workflow sessions are recorded in the dashboard catalogue. Four sessions (#16, #17, #18 and #25) include complete database-specific storage observations for both engines. Their three within-session repetitions are reduced to one mean per workload before across-session analysis. Ten workflow sessions remain a small descriptive cohort and do not establish general performance conclusions.

These are material deviations. Results must be described as a focused partial replication / partial validation and not as reproduction of the paper's complete findings.


## Hosted 1M-row execution profile

The opt-in GitHub Actions workflow uses two service containers on one ephemeral public-repository runner: PostgreSQL 17 and MySQL 8.4. Each database container is capped at 2 vCPU and 8 GiB memory. The runner host currently advertises 4 vCPU, 16 GiB RAM and 14 GiB SSD; exact host values and database patch versions are recorded for every run. Both databases are prepared and benchmarked sequentially, and engine order alternates by workflow run number.

Each engine uses the same generator, simplified schema, 1M `sales_order` rows, 5,000 customers, a 10,000-row write-probe baseline and 10,000-row measured write batch, one untimed warm-up per workload and three measured repetitions. After loading, the workflow runs PostgreSQL `ANALYZE` or MySQL `ANALYZE TABLE` for `customer` and `sales_order` before timing. The six measurements are SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. Preparation is destructive but occurs only inside disposable CI service containers.

This is an intentionally limited feasibility profile. It does not emulate the paper's complete VM, storage, schema, four engines or test procedure. The workflow permits a manually confirmed 3M trial only after the latest 1M catalogue preflight is eligible and live root free-space checks pass before each engine. 5M remains disabled. The current controlled workflow retains artifacts for 90 days; download and archive any results needed beyond that period.


## Paired-run validation and descriptive summary

Before the hosted workflow uploads a successful paired result, a validation script requires both engine outputs to contain exactly six workload IDs × three completed measured repetitions, with unique repetition numbers, finite positive durations, matching source revision/workflow run/scale/timing-boundary metadata, and consistent batch-memory records. A mismatch fails the summary step rather than producing a misleading comparison. The summary contains mean, median, sample standard deviation, minimum, maximum and coefficient of variation for each engine/workload, plus a per-workload mean ratio. It intentionally does not produce a single overall winner. The raw CSV remains the primary evidence; the summary is a convenience derived from it.

The summary is still descriptive of one paired run. Three repetitions within one run are not three independent experimental sessions. Engine defaults differ, cache state is uncontrolled and the two databases are sequential on one ephemeral runner. Repeat complete workflow runs, alternate engine order, and inspect variability before making stronger claims. Batch-level container memory remains a contextual measurement, not a per-query memory metric.


## Multi-session aggregation (added 2026-12-24)

The initial paired summary describes one workflow run. For repeatability across independent runs, `scripts/summarize_sessions.py` accepts two or more validated `paired-summary.json` files. It checks unique workflow run IDs, the same 1M scale, schema, timing boundary, engine pair and six workload set. For each engine/workload it aggregates the per-session mean, then reports mean/median/range and sample standard deviation between sessions. It also reports how often each engine had a lower session mean. It does not pool the three within-session repetitions as though they were independent sessions, run significance tests, or create a universal winner. Batch-level memory observations remain listed per workflow session.

The controlled workflow currently stores artifacts for 90 days. The tool reads downloaded summaries; it does not access GitHub or download artifacts automatically. This supports descriptive repeatability checks without changing the experiment's hardware or database setup.


## Source-checked comparison with the paper

The ScienceDirect article page was re-opened for this iteration. Its methodology and results text state that the paper compares MySQL, PostgreSQL, SQL Server and Oracle; uses isolated VirtualBox VMs with 2 CPU cores, 8 GB RAM and 60 GB storage; and uses a grocery-store schema normalized to 3NF. Its tested dataset sizes are 1M, 2M, 3M, 4M and 5M rows. It reports three runs per query and describes these as cold starts with no warm-up. Its eight operations include simple SELECT, one LEFT JOIN, two LEFT JOINs, COUNT, SUM, INSERT, UPDATE and TRUNCATE. INSERT/UPDATE/TRUNCATE are described as stored-procedure operations on product_image. The paper measures execution time and memory. See the linked article and DOI above, especially Methodology, Dataset, Software and Hardware, and Results and Discussion.

The current lab deliberately narrows that design:

| Dimension | Published paper | This lab's current controlled Actions run |
|---|---|---|
| Engines | MySQL, PostgreSQL, SQL Server, Oracle | MySQL and PostgreSQL only |
| Host isolation | Separate VMs per engine | Two service containers on one ephemeral hosted runner |
| Resource allocation | 2 CPU, 8 GB RAM, 60 GB VM storage per engine | Per-container cap of 2 CPU and 8 GiB RAM; storage/host conditions differ |
| Data model | Grocery-store schema normalized to 3NF | Simplified customer / sales_order / write_probe schema |
| Dataset scales | 1M, 2M, 3M, 4M, 5M | Automatic runs at 1M; manually confirmed 3M path is guarded and not yet empirically executed; 5M disabled |
| Query coverage | Eight operations, including two-LEFT-JOIN and TRUNCATE | Six statements: SELECT, one JOIN, COUNT, SUM, INSERT, UPDATE |
| Repetitions | Three cold-start runs, no warm-up | One untimed warm-up plus three measured repetitions |
| Timing | Paper's Python process-restart/cold-start approach | Client-observed timing with full fetch for SELECT/JOIN, scalar fetch for COUNT/SUM, and commit for writes |
| Memory | Paper reports memory for individual query experiments | Docker-reported peak memory sampled over the entire engine batch; not attributable to a query |

The controlled workflow therefore does not reproduce the paper's cold-start policy, host topology, schema, four-engine scope, full scale progression, or per-query memory measurement. Its batch-memory observation is useful contextual resource evidence only. The result dashboard must not imply that this is the paper's memory metric or that the paper's rankings have been validated.

The paper's methodology describes cold-start process restarts with no warm-up, while the current workflow intentionally uses one untimed warm-up to reduce first-execution effects in a sequential hosted-container experiment. This is a methodological deviation, not a claim of equivalence. Keep it visible in presentations and any future interpretation.


## Independent-session reporting

The recorded-results dashboard separates the latest paired workflow run from the across-session view. The latter includes only catalogue entries matching the latest session's row count, schema, timing boundary, repetition/warm-up counts and exact PostgreSQL/MySQL versions, with complete means for all six SQL statements on both engines. For each engine/workload it reports the mean of workflow-level means and the sample standard deviation between workflow sessions. Direction counts are paired within each workflow. Three repetitions inside one workflow are not treated as three independent sessions. Run-level memory peaks are shown by session and remain explicitly separate from per-query timings. With fewer than two compatible sessions, the dashboard displays an insufficiency message rather than a comparison. As of main-branch run #25 (25 December 2026), the catalogue contains ten published 1M sessions; the latest compatible cohort remains descriptive evidence only and too small for strong general claims.


## Independent-session aggregation contract

The command-line multi-session aggregator and browser cohort use the same compatibility boundary. A session is eligible only when scale, schema, timing boundary, measured repetition count, warm-up count and exact PostgreSQL/MySQL engine versions match the cohort reference.

Each paired summary is validated before aggregation:
- exactly the six agreed workload statements for both engines;
- a finite positive mean and exactly the declared number of finite positive repetition values for each workload;
- the stored mean agrees with the arithmetic mean of its repetition values to the published three-decimal precision;
- exact engine-version strings are present;
- each engine has a positive whole-batch Docker memory peak, at least two samples, and an explicit whole-engine-batch scope;
- workflow ID and source revision are present, and workflow IDs are unique across sessions.

A mismatch rejects the cohort rather than silently pooling incomparable experiments. The aggregator computes descriptive statistics across per-session means; it does not pool within-session repetitions, infer significance, or produce a universal winner.


## Host root-filesystem headroom (added 2026-12-25)

The GitHub Actions wrapper samples `shutil.disk_usage("/")` before, during and after each engine batch. It records total bytes at start, free bytes at start, minimum observed free bytes, free bytes at end, sample count and interval. This is a shared host root-filesystem observation. It cannot be attributed to an individual database container or Docker writable layer and is not a database-volume size measurement. The paired summarizer requires the metadata and resource JSON copies to match exactly; the publisher and browser validate the same provenance fields. Historical catalogue entries without this optional observation remain valid for timing comparisons, but are marked as having no disk sample in the resource history.

Artifacts recovered for workflow runs 51663594755 (run #13) and 51663603800 (run #14) include the original per-engine metadata. Their observed root filesystem total was 154,993,672,192 bytes (about 144.3 GiB). The minimum free space in those batches ranged from 89,442,017,280 to 89,855,377,408 bytes (about 83.3–83.7 GiB). This is the filesystem reported by the runner process, not a guarantee of database-volume capacity or a replacement for current GitHub runner documentation. The official public runner table currently lists 14 GB SSD; this difference is retained as a platform-observation discrepancy rather than used to assume larger-scale capacity. 3M/5M remain disabled until a controlled scale trial and database-specific volume accounting are completed.

## Database storage footprint for scale feasibility (2026-12-25)

The hosted runner records database-specific storage at two boundaries: immediately before destructive preparation and immediately after the engine's full benchmark batch. It identifies the PostgreSQL `/var/lib/postgresql/data` or MySQL `/var/lib/mysql` Docker data mount with `docker inspect`, measures the host-side mount source using `sudo du -sb`, and records the container writable-layer size from Docker's size inspection. The paired summarizer verifies the observation is copied consistently into metadata and the resource JSON, and the publisher rejects missing or internally inconsistent storage records.

These are **boundary footprint observations**, not peak disk usage. They do not capture transient files that grow and disappear between snapshots, and they do not measure the shared host filesystem's unrelated activity. They are not query-performance metrics and are not displayed as per-workload results. Use the observed volume growth, the absolute ending footprint, writable-layer growth and host minimum-free-space observation together when planning a scale trial. Do not extrapolate a 3M/5M capacity claim from one 1M run; require repeated paired observations and a documented remaining-space safety margin. The measurement adds only two directory-size traversals per engine batch, outside the timed workload intervals.


## Source verification status (2026-12-25)

The cited article is Kurniadi, Vivian Agatha Andrea, Jerry Panjaya and Kenny Jingga (2025), *Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data*, Procedia Computer Science 269, 150–160, DOI [10.1016/j.procs.2025.08.268](https://doi.org/10.1016/j.procs.2025.08.268). The DOI resolver and publisher page were not accessible during this review. The indexed bibliographic record confirms title, authors, journal, pages and DOI, but does not provide enough full-text method detail to verify exact tested engine versions, hardware, dataset sizes, configuration or measurement procedures.

The matching Library PDF is a ten-slide presentation deck, not the original publisher article. It explicitly leaves engine versions, dataset sizes, hardware/OS, configuration and result values as placeholders. Its overview identifies MySQL, PostgreSQL, SQL Server and Oracle, and the six SQL statements SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. Do not treat the deck's placeholders as paper evidence. See [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md).

Until the original full text is obtained, the implementation's deviations are described from verified project evidence only: two engines rather than four; simplified synthetic customer/sales_order/write_probe schema rather than a verified copy of the paper's schema; hosted GitHub runner and container limits rather than the paper's unverified hardware; client-observed full-fetch/commit timings; one warm-up and three repetitions; whole-engine-batch memory observation rather than a verified per-operation memory method. This remains a focused partial replication, not full validation.
