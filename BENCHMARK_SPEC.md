# Focused benchmark specification

## Purpose and claim boundary

This project is a **focused partial replication / validation exercise**, not a complete reproduction of the 2025 paper. It selects a small set of representative operations to make the research question demonstrable in a short classroom presentation.

The browser dashboard has an illustrative model and an optional live API mode. The API can execute against operator-provided PostgreSQL/MySQL databases, but it is not deployed. A separate GitHub Actions workflow provides real paired-engine execution at 1M and a manually confirmed, evidence-gated 3M path on ephemeral service containers. The 3M path has not yet produced an empirical run. Do not treat the illustrative model as evidence or the hosted run as a reproduction of the paper.

Reference: *Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data* (2025), [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1877050925026134), DOI: 10.1016/j.procs.2025.08.268.

## Selected workload scope

Four categories, represented by six separately timed statements:

| Category | Test | Purpose |
|---|---|---|
| Read | Simple SELECT | Baseline scan/read workload |
| Relational | SELECT + JOIN | Join processing across related tables |
| Analytical | COUNT and SUM | Aggregation over a large fact table |
| Write | INSERT | Insert a prepared batch of rows |
| Write | UPDATE | Update a deterministic subset of existing rows |

TRUNCATE is excluded from the main demonstration. It measures a table-maintenance operation and is not needed to communicate the core read, join, aggregate and write comparison.

### Implemented logical query scope

The hosted runner uses the simplified synthetic `customer` / `sales_order` / `write_probe` schema documented in [BENCHMARK_RUNNER.md](BENCHMARK_RUNNER.md). It is not claimed to reproduce the original paper's schema. The following six statements express the implemented logical workload:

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
- Automatic hosted runs remain 1M. A manual 3M trial is separately gated by a storage preflight requiring at least three independent sessions, explicit operator confirmation and live free-space checks before each engine. 5M remains disabled.
- Generate and load data outside the timed interval.
- Randomise or rotate engine order between repetitions when possible to reduce systematic order effects.
- Report every repetition and the arithmetic mean; also retain median and spread where available. Never hide failed or timed-out runs.

The four dashboard categories expand to six separately timed statements: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. COUNT and SUM remain distinct measurements within Aggregation; INSERT and UPDATE remain distinct measurements within Write. At 3 scales × 3 repetitions this is 54 timed statements per engine.

## SUM correctness oracle

For runner-prepared datasets, the deterministic generator accumulates the expected sales total as integer cents while it creates each row. The value is stored in run metadata. Every measured SUM query returns the database aggregate; after the timer stops, the runner converts that value to cents and requires an exact match with the preparation oracle. The per-repetition evidence records the observed cents and a successful oracle-match flag. The paired summarizer and catalogue publisher reject missing or inconsistent oracle evidence.

This oracle is independent of the SQL aggregate but shares the deterministic row-generation code path; it is not a second database query. The aggregate is measured with result retrieval, while the comparison is outside the timed interval. For externally prepared API/CLI databases, the generator oracle is unavailable: those runs explicitly use a non-NULL-only SUM check and must not be described as oracle-validated. Prepared and external SUM validation modes remain distinguishable in metadata.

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
- The lab uses a simplified synthetic `customer` / `sales_order` / `write_probe` schema, not the article's Faker-generated grocery-store schema normalized to 3NF across eight tables.
- The lab measures one LEFT JOIN; the article reports both one-LEFT-JOIN and two-LEFT-JOIN workloads. The second join is intentionally excluded from this focused scope.
- The lab's SUM is ungrouped over `sales_order.sales_amount`; the article groups `SUM(sales_amount)` by `receipt_number` on `sales_order_detail`.
- INSERT and UPDATE use a prepared 10,000-row `write_probe` batch, not the article's stored-procedure loops against `product_image`.
- The lab uses PostgreSQL 17.12 and MySQL 8.4.13 only, not the article's MySQL 8.0.37, PostgreSQL 13.0, SQL Server 2019 Update 30 and Oracle 19c.
- The lab's hosted containers run sequentially on a GitHub-hosted runner; the article uses separate VirtualBox VMs on a local Windows 11 host, with 2 vCPU / 8 GB / 60 GB per VM.
- The lab uses one untimed warm-up and three measured repetitions. The article reports three repetitions and Python-process restarts between runs, with no warm-up; a Python process restart alone does not establish a database/OS cache flush.
- The lab uses explicit client-observed fetch/commit boundaries and a one-second-sampled whole-engine-batch Docker memory peak. The article's elapsed time includes connection establishment, query execution and result handling; its exact memory API, units and attribution method are not specified in the accessible text.
- The article tests 1M, 2M, 3M, 4M and 5M; the lab automatically runs 1M, offers only a manually confirmed/guarded 3M path, and keeps 5M disabled.
- The article includes a cost comparison; cost is outside this lab's agreed scope.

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


## Paper comparison and verification boundary

The original publisher full text is now accessible and was reviewed on 26 December 2026. See [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md) for the verified methodology, article-reported specifications and exact deviation boundary. The matching Library PDF remains a presentation deck, not the article.

The article reports four engines (MySQL 8.0.37, PostgreSQL 13.0, SQL Server 2019 Update 30, Oracle 19c), VirtualBox 7.0.14, Python 3.9, a Windows 11 host with an i9-12900H / 16 GB RAM / 1 TB NVMe, and separate 2-vCPU / 8-GB / 60-GB VMs. It describes a Faker-generated 3NF grocery dataset and 1M–5M scales at 1M increments. The results section lists eight operations: SELECT, one LEFT JOIN, two LEFT JOINs, COUNT, grouped SUM, INSERT, UPDATE and TRUNCATE. Three repetitions are reported; the runner restarts the Python process between runs and describes this as cold start, but the text does not document a database or OS cache flush. The article's elapsed response time includes connection establishment, query execution and result handling. Its memory API, units and exact attribution method are not specified.

| Dimension | This lab | Original article |
|---|---|---|
| Engines | PostgreSQL 17.12 and MySQL 8.4.13 | MySQL 8.0.37, PostgreSQL 13.0, SQL Server 2019 Update 30, Oracle 19c |
| Environment | Sequential service containers on a GitHub-hosted runner; each capped at 2 vCPU / 8 GiB | Separate VirtualBox VMs, each 2 CPU / 8 GB / 60 GB, on a Windows 11 / i9-12900H / 16 GB host |
| Schema | Simplified synthetic customer / sales_order / write_probe | Faker grocery-store dataset, normalized to 3NF; eight tables and table-specific row counts |
| Scales | Automatic 1M; manually confirmed and guarded 3M; 5M disabled | 1M, 2M, 3M, 4M and 5M |
| Workloads | Six statements grouped into four categories; one LEFT JOIN; no TRUNCATE | Eight operations, including two-LEFT-JOIN, stored-procedure writes and TRUNCATE |
| Repetitions | One untimed warm-up plus three measured repetitions | Three runs; Python process restarted between runs; no warm-up described |
| Timing | Client-observed full fetch / scalar fetch / commit boundaries | Host Python response time includes connection, execution and result handling |
| Memory | Docker-reported peak for the entire engine batch, sampled once per second | Process memory is named, but exact API, units and per-query attribution are not specified |
| Additional scope | No cost comparison | Includes an RDBMS hosting-cost comparison |

The paper reports its own performance conclusions; this lab's recorded PostgreSQL/MySQL observations are separate and must not be used to validate or restate those conclusions. The lab remains a focused partial replication / partial validation, not a full reproduction of the four-engine study.

## Independent-session reporting

The recorded-results dashboard separates the latest paired workflow run from the across-session view. The latter includes only catalogue entries matching the latest session's row count, schema, timing boundary, repetition/warm-up counts and exact PostgreSQL/MySQL versions, with complete means for all six SQL statements on both engines. For each engine/workload it reports the mean of workflow-level means and the sample standard deviation between workflow sessions. Direction counts are paired within each workflow. Three repetitions inside one workflow are not treated as three independent sessions. Run-level memory peaks are shown by session and remain explicitly separate from per-query timings. With fewer than two compatible sessions, the dashboard displays an insufficiency message rather than a comparison. Current catalogue: 17 paired 1M timing sessions; 11 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30, #31, #32). Latest successful paired run: #32 (workflow run ID 51978184350). The latest corrected 3M preflight, generated by run #32, is eligible for manual trial review only; it is not a capacity guarantee or authorization. The latest compatible cohort remains descriptive evidence only and too small for strong general claims.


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


## Source verification status (updated 2026-12-26)

The ScienceDirect publisher full text is now accessible and was reviewed on 26 December 2026. The prior statement that the publisher full text was unavailable is superseded. Article-reported versions, hardware, VM topology, dataset table counts, scales, query set, repetition policy and timing boundary are summarized in [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md). The exact memory-measurement API, units and attribution remain unspecified in the accessible article text.

The project description and deviation list use the verified article methodology while retaining the focused two-engine scope. Do not treat the article's reported results as results of this lab.


## Dashboard comparison reliability rule (added 2026-12-26)

The dashboard displays descriptive means, medians and within-run sample CV. It labels a lower mean as comparable only when each engine has exactly three successful measured repetitions for that statement and each engine's sample CV is ≤ 10%. If either engine fails that display rule, both means remain visible but the comparison label is withheld. This 10% cutoff is a conservative project-specific presentation rule, not a threshold from the source paper, not a statistical significance test, and not a substitute for more repetitions or independent sessions. Raw repetitions are retained and exportable.


## Result-correctness checks

Every measured SELECT and JOIN fetches the complete result set and verifies that the number of rows received matches the requested `sales_order` scale. COUNT is checked against that same target row count. SUM must return a non-NULL scalar. INSERT and UPDATE verify the expected number of marked rows in the dedicated write-probe table. These checks are reported per measured repetition in the raw CSV as `result_validation`; the validation queries/checks are outside the timed interval where possible. A failed check fails that engine run rather than publishing a timing as a successful observation. These are workload-level sanity checks, not a full independent audit of every returned value or a proof that two engines use identical query plans.


## Per-repetition result validation evidence

Each measured CSV row carries a JSON result_validation object produced by the runner after the timed interval. The paired summarizer also requires each evidence object's repetition number to match its exact CSV measurement row and requires a positive integer write-batch size in engine metadata. This prevents valid evidence from one repetition being copied onto another row. It requires valid evidence for all 36 engine/workload/repetition combinations before producing a paired summary: SELECT and JOIN fetched-row counts must equal the requested fact-table row count; COUNT must equal that count; SUM must be non-NULL and, when preparation produced an independent oracle, its integer-cent value must match that oracle; INSERT and UPDATE must verify the prepared marked write-row count. For externally prepared data without an oracle, SUM is explicitly limited to a non-NULL scalar check. The publisher refuses a summary with missing, failed or misnumbered validation evidence. The recorded raw-observation CSV includes the validation result and JSON evidence on each corresponding measurement row. Historical catalogue entries created before this contract remain readable without validation fields and are not retroactively represented as having passed these checks. These checks establish result shape/cardinality, the available SUM oracle check, and marked-write counts only; they do not compare every returned cell or prove semantic equivalence of both engines.


The browser-side catalogue validator independently checks workload-specific result evidence when the newer per-repetition contract is present: fetched row counts for SELECT/JOIN, exact COUNT result, marked write-row count for INSERT/UPDATE, and SUM according to the published validation mode. For `prepared_dataset_oracle`, each SUM repetition must carry the exact integer-cent result and a true oracle-match flag matching `method.expected_sum_cents`; a non-NULL scalar alone is insufficient. For `external_dataset_non_null_only`, the browser requires a non-NULL scalar and rejects any claimed cents/oracle-match fields because no preparation oracle exists. Historical sessions without this field remain readable as legacy observations, but their raw CSV rows are explicitly labelled `legacy-no-result-validation`; they are not retroactively certified. The write-row expectation and SUM validation mode/oracle are carried in published method metadata so the browser can verify them without guessing.
