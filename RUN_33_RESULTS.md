# Run #33 — validated 1M paired benchmark

**Status:** successful real-engine Actions run; published to the empirical catalogue.  
**Workflow:** [Controlled PostgreSQL and MySQL benchmark #33](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52169143701)  
**Source revision:** [5a994abd6619cb0bcdb8207229ecb6176a977f5a](https://github.com/adithyahhegde/DBMS-Presentation/commit/5a994abd6619cb0bcdb8207229ecb6176a977f5a)  
**Artifact:** [db-performance-lab-1m-52169143701](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/52169143701) · artifact ID `18000070580` · SHA-256 `05a036ba94b6e2b3014a59a3485749c28331e71c44f395ae518fbd786883575b`

## What executed

- Dataset scale: 1,000,000 `sales_order` rows.
- Engines: PostgreSQL 17.12 and MySQL 8.4.13.
- Runner: GitHub-hosted Ubuntu 26 image `20261214.36.1`, x86_64, 4 logical CPUs and 15,983 MiB reported host memory.
- Each database service was capped at 2 CPU cores and 8 GiB memory. Engines ran sequentially; run #33 order was MySQL then PostgreSQL.
- One untimed warm-up and three measured repetitions for each of six SQL statements per engine.
- 36 measured operation repetitions total. All 36 have passing operation-level result evidence in the raw CSV and paired summary.

## Client-observed execution time

Values below are the three-repetition arithmetic means in milliseconds from the validated paired summary. They are descriptive observations from this run, not paper results.

| Category | Statement | PostgreSQL mean (ms) | MySQL mean (ms) | PostgreSQL CV | MySQL CV |
|---|---|---:|---:|---:|---:|
| Simple SELECT | SELECT | 690.573 | 1,797.231 | 1.18% | 0.14% |
| SELECT + JOIN | LEFT JOIN | 795.993 | 1,687.156 | 1.06% | 0.78% |
| Aggregation | COUNT | 21.626 | 60.706 | 1.45% | 0.62% |
| Aggregation | SUM | 56.069 | 108.137 | 27.22% | 0.08% |
| Write operations | INSERT | 168.142 | 57.376 | 4.97% | 3.41% |
| Write operations | UPDATE | 27.548 | 27.653 | 16.63% | 0.95% |

The dashboard's project-specific comparison rule requires exactly three measured repetitions and a within-run sample CV no greater than 10% for both engines. It therefore withholds comparative labels for SUM and UPDATE in this run because PostgreSQL exceeded that threshold. The other four statements meet the rule in this run. This is a display-quality gate, not a statistical significance test.

### Timing boundaries

- SELECT and JOIN: client-observed elapsed time includes fetching the complete result set.
- COUNT and SUM: includes scalar result retrieval.
- INSERT and UPDATE: includes transaction commit.
- Correctness checks occur after the timing clock stops where possible.
- Connections are already open; connection establishment is not included.

## Operation correctness evidence

Each engine completed three measured repetitions of SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. The runner checked complete SELECT/JOIN row counts, exact COUNT, prepared-dataset SUM against the independent integer-cents oracle, and the expected 10,000 marked write-probe rows after INSERT/UPDATE. All checks passed.

The expected prepared-dataset SUM was `124,922,461,960` cents for both engines. This is a deterministic data-generation oracle, not a result copied from the paper. These checks validate result shape and the selected aggregate oracle; they are not a row-by-row content-equivalence audit.

## Memory and storage observations

Memory is a whole-engine-batch resource observation, not a per-statement metric.

| Engine | Maximum observed Docker memory sample | Container limit | Samples | Observed sampling span |
|---|---:|---:|---:|---:|
| PostgreSQL | 153,826,099 B (146.7 MiB) | 8 GiB | 16 | 30.067 s |
| MySQL | 602,092,339 B (574.1 MiB) | 8 GiB | 18 | 34.077 s |

The sampler requested a one-second interval, but actual observed gaps were approximately 2.001–2.008 seconds. The reported peak is the maximum captured sample; short-lived peaks between samples may be missed. The scope includes preparation, warm-up and all measured workloads. Docker's Linux CLI memory display subtracts cache.

Database data-volume growth was 412,832,932 B for PostgreSQL and 176,581,834 B for MySQL, measured with two boundary snapshots around the complete engine batch. These storage values are used only for scale-feasibility screening; they are not peak storage or an additional query-performance metric. The minimum shared runner root-filesystem free-space observation across the two engine batches was 89,460,215,808 B.

## Larger-scale preflight

The run artifact's 3M preflight reports 12 independent storage-observed 1M sessions, one comparable runner profile, zero screening blockers and a projected additional combined data-volume requirement of 1,179,009,756 B under its linear screening assumption. Decision: `eligible_for_manual_trial_review`.

This does **not** start or authorize a 3M experiment. A separate manual dispatch on `main` still requires explicit confirmation and two live free-space guards immediately before each engine's destructive preparation. 5M remains disabled; its linear projection is not a capacity guarantee.

## Interpretation boundary

This is one paired 1M run on a shared ephemeral hosted runner. Repetitions within the workflow are not independent sessions. The schema, engine versions, execution environment, workload set, timing boundary and memory instrumentation differ from the 2025 paper. This run supports only a descriptive comparison of these six statements on these two engine versions under this runner configuration. It does not establish a universal fastest database, production readiness, statistical significance, or validation of the paper's four-engine conclusions.

The project remains a **focused partial replication / partial validation**. See [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md), [REPLICATION_MATRIX.md](REPLICATION_MATRIX.md), [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) and [SCALE_FEASIBILITY.md](SCALE_FEASIBILITY.md) for the full deviation and measurement definitions.
