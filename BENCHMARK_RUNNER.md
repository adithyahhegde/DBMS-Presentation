# Real benchmark runner (experimental)

A command-line harness executes predefined workloads against PostgreSQL or MySQL. It runs against databases you control; it is not a hosted service.

## Requirements

- Python 3.10+
- A reachable PostgreSQL or MySQL instance and a dedicated disposable database
- Install drivers with: pip install -r benchmark/requirements.txt
- For direct CLI use, set DB_HOST, DB_PORT, DB_NAME, DB_USER and DB_PASSWORD.

## Prepare and run

PostgreSQL:

    python -m benchmark.runner --engine postgresql --scale 1000000 --prepare --allow-destructive-prepare
    python -m benchmark.runner --engine postgresql --scale 1000000

MySQL (set DB_PORT=3306):

    python -m benchmark.runner --engine mysql --scale 1000000 --prepare --allow-destructive-prepare
    python -m benchmark.runner --engine mysql --scale 1000000

Preparation is destructive: it drops and recreates customer, sales_order and write_probe. Use only a dedicated disposable database. Start at 1M. A manually confirmed 3M Actions run is available only after evidence preflight and two live free-space guards; 5M is disabled.

## Workloads and timing

Six statements are measured separately: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. SELECT/JOIN include complete result fetching in batches; COUNT/SUM include result retrieval; writes include commit. Write reset and correctness verification are outside the timed interval. Writes use a dedicated write_probe table.

### SUM result validation

When this runner prepares the deterministic dataset, it accumulates the expected sales total in integer cents during generation and stores it in metadata. Sales amounts and write-probe monetary values are passed to the database driver as exact `Decimal` values, not binary floating-point values. Each SUM result is checked against the independent preparation oracle after the timed query returns. For externally prepared databases, the oracle is unavailable; metadata explicitly records a non-NULL-only check instead.

## Output and limitations

- CSV measurements and a companion JSON metadata file are written to the output path.
- Successful executions are labelled empirical_client_observation.
- The direct CLI does not collect memory or host-disk samples. The GitHub Actions wrapper adds Docker container-memory and host root-filesystem headroom observations with explicit scopes.
- Single client; no concurrency test. Schema is simplified, not a full reproduction of the paper's grocery schema.
- Runs on different hosts or resource configurations must not be combined into a direct ranking.
- Cache state is uncontrolled. Three repetitions do not imply a controlled cold-cache experiment.
- SELECT/JOIN include ORDER BY order_id; this affects the measured query plan and is documented.
- Preparation requires --allow-destructive-prepare as an explicit acknowledgement.

## API

For server-side asynchronous jobs, use [BENCHMARK_API.md](BENCHMARK_API.md). The API uses engine-specific variables (DB_POSTGRESQL_* and DB_MYSQL_*), maps them to the CLI's standard DB_* variables in each worker subprocess, and does not expose credentials. API jobs require pre-created tables and never invoke destructive preparation.

This is an initial real-execution milestone, not full validation of the paper. The static dashboard catalogue contains validated paired summaries; complete raw CSVs and metadata remain in the linked Actions artifacts.


## No-laptop 1M-row paired run

The repository's **Controlled PostgreSQL and MySQL benchmark** GitHub Actions workflow provisions PostgreSQL 17 and MySQL 8.4 service containers on the same ephemeral public-repository runner. It applies 2 vCPU / 8 GiB memory ceilings to each database container, alternates engine order by workflow run number, and executes both engines sequentially. It prepares 1M rows, refreshes table statistics after loading, and runs all six statements with one untimed warm-up and three measured repetitions. The write-probe baseline and each INSERT/UPDATE batch are 10,000 rows; INSERT keys are outside the baseline key range. Automatic triggers remain at 1M. A manually confirmed 3M dispatch is available only on main after a fresh evidence preflight and live disk guards immediately before each engine; 5M remains disabled.

The wrapper `scripts/run_ci_benchmark.py` keeps a persistent Docker stats stream open with a requested one-second sampling interval and adds a final one-shot boundary observation after the workload. It records elapsed time, usage bytes and the memory limit for every valid observation. Docker daemon cadence and runner scheduling are variable: the requested interval is not a maximum-gap guarantee, so the report preserves the actual sample count and minimum/maximum observed gaps. Before deriving the sampled maximum, it rejects missing, negative, non-integer or malformed byte values and rejects a container memory limit that changes during one engine batch. It summarizes the actual sample count, minimum and maximum sample gaps because Docker CLI calls and runner scheduling make cadence differ from the requested interval. Publication cross-checks that count and rejects cadence summaries whose minimum/maximum gap bounds cannot mathematically produce the recorded observation span (allowing for three-decimal rounding). The paired summarizer and publisher also require the sampled maximum to be no greater than the inspected container memory limit, require that limit to match the normalized runner profile, and preserve the whole-batch/non-per-statement scope and Docker cache-adjusted source description. A record that contradicts its resource ceiling or measurement scope is rejected before catalogue publication. The peak covers the complete engine batch, including data preparation and warm-ups; it is the maximum observed sample, not a continuously captured absolute peak, and is not a per-query memory measurement. It also samples free space on the runner root filesystem when valid memory observations arrive and at batch boundaries, recording starting, minimum-observed and ending free bytes. This is host-wide filesystem headroom, not a measurement attributable to either database. Separately, immediately before preparation and after the full engine batch, it measures the exact database data mount with host-side `sudo du -sb` and records Docker's container writable-layer size. The resulting start/end values and deltas are database-specific storage-footprint observations, not peak storage measurements; temporary files that appear and disappear between the two snapshots are not captured. These boundary-only snapshots avoid repeatedly traversing a growing database directory during timed work. They are intended for scale feasibility, not as an additional query-performance metric. A single 1M observation does not establish that 3M or 5M will fit. The metadata and resource JSON both record the exact engine version, runner details, resource limits, Docker memory peak, host root-filesystem disk observation, database data-volume boundary sizes, writable-layer boundary sizes, sample counts and source revision. The Actions artifact also includes runner-filesystem-diagnostics.json: findmnt and df records for root/workspace plus lsblk device topology. This diagnostic is outside timed queries and is not a performance metric or capacity authorization. The paired summarizer verifies that the disk and database-storage observations match between the two files before publication. Raw measurement CSV and metadata are uploaded as a GitHub Actions artifact with 90-day retention.

After both engines finish, `scripts/summarize_ci_benchmark.py` validates that the paired run contains exactly 18 completed measurements per engine, three repetitions for each of the six workloads, matching source/run provenance, identical timing boundaries, and internally consistent batch-memory metadata. It emits `paired-summary.json` and `paired-summary.csv` with mean, median, sample standard deviation, min/max and coefficient of variation per engine/workload, plus a descriptive per-workload mean ratio. It does not declare an overall winner. The workflow retains the complete artifact for 90 days.

This path requires no local database installation and no paid external database service. It is not a public API. On a successful main-branch run, the workflow validates and publishes the paired summary to the static dashboard catalogue; raw per-repetition CSVs and full metadata remain in the Actions artifact. Download and preserve the artifact before its 90-day retention period expires.


## Combining independent paired sessions

Download at least two separate workflow artifacts and extract each `paired-summary.json`. Then run:

    python scripts/summarize_sessions.py run-5/paired-summary.json run-6/paired-summary.json --output-dir multi-session-results

The output contains JSON and CSV. Each session's six per-workload means are the aggregation units. Three repetitions inside one workflow are first summarized by that workflow and are never counted as three independent sessions. The script rejects duplicate workflow run IDs, different scales, incomplete workload sets, and mismatched schema/timing boundaries. It preserves run-level memory observations separately. It does not calculate p-values or an overall winner.


## Larger-scale storage preflight

Automatic hosted runs remain at 1M. A separate manually confirmed 3M path is available after the storage evidence screen passes and a fresh live disk guard passes immediately before each engine. 5M remains disabled.

Run:

    python scripts/assess_scale_feasibility.py --target-scale 3000000
    python scripts/assess_scale_feasibility.py --target-scale 5000000

The tool reads data/recorded-results.json, requires at least three independent 1M paired sessions with database data-volume, host-disk and normalized runner-profile observations for both engines, and checks exact engine versions, schema/timing/repetition method and runner image/OS/CPU/RAM/container-limit consistency. It uses the lowest historically observed root-filesystem free-space value as its screening basis and retains a fixed 4.2 GB operational reserve. GitHub documents 14 GB SSD capacity, not 14 GB guaranteed free space. Root filesystem total is diagnostic context; the live guard remains mandatory. The benchmark workflow now generates 3M and 5M preflight JSON reports after publication and includes them in the same 90-day artifact. The linear projection is not a measured larger-scale footprint. A passing result is only eligible for manual trial review; the tool never starts a benchmark or enables a scale. See SCALE_FEASIBILITY.md for assumptions and current blockers.


## Guarded 3M hosted trial

The Actions workflow defaults to 1M. A manual 3M dispatch on main requires the 3000000 scale choice and explicit confirmation. Before execution, it recomputes the 3M evidence preflight from the published 1M catalogue and checks current root-filesystem free space against projected additional database-volume growth plus a 4.2 GB reserve. After the first engine completes, it repeats the live check for the remaining engine. A failed check stops the job. A passing check is not a capacity guarantee; the 3M artifact is kept separate from the 1M catalogue. 5M is not enabled.


## Guarded 3M workflow integrity

A manual 3M dispatch is permitted only on `main` with the explicit confirmation input. The workflow recomputes the evidence preflight before loading data. It then invokes `scripts/guard_scale_trial.py` immediately before the first engine's destructive preparation, passing both engines in the actual alternating execution order. After the first engine completes and its container is stopped, it invokes the guard again for the remaining engine only, before that engine's preparation. Both JSON decisions are retained in the uploaded `results/` artifact. A failed guard exits before the corresponding runner invocation. Automatic triggers continue to resolve to 1M; 5M is not an execution option.

The workflow concurrency group uses GitHub Actions queue mode so additional benchmark runs wait rather than silently replacing an already-pending run. GitHub documents a maximum of 100 queued runs per concurrency group; a full queue rejects additional runs. This is operational protection, not a guarantee of runner availability.


## 3M paired-summary guard validation

For a 3M run, the paired summarizer additionally requires the fresh eligible preflight and both successful live guard reports. It verifies unique independent workflow IDs, one comparable runner profile and the 1 MiB host-memory tolerance, the preflight projection, the first guard's actual two-engine order, the second guard's remaining-engine-only projection, reserve arithmetic, and observed free space. A 3M paired summary is not written unless all evidence is present and internally consistent. A passing guard remains a safeguard, not a capacity guarantee.

## 3M guard evidence contract

The live 3M guard re-validates the generated preflight before reading current free space. It requires unique workflow IDs and one source revision per counted storage session, one exact version per engine, one common schema/timing/repetition signature, matching per-engine growth and combined projection, and the fixed 4,200,000,000-byte reserve. A caller cannot lower that reserve through the CLI. Each guard artifact records the exact preflight workflow IDs and source revisions used. The first check projects both remaining engines; the second rechecks only the engine that has not yet been prepared. A passing guard remains a point-in-time free-space check, not a capacity guarantee.


## Result correctness and timing boundary

Each measured SELECT and JOIN fetches the complete result and counts rows while the fetch is timed. The expected cardinality check is evaluated after the timer stops, so the check itself is not included in the reported duration. COUNT is compared with the requested fact-table row count; SUM is checked according to the validation mode above. INSERT and UPDATE verify the expected marked write-probe row count after commit. The per-repetition CSV includes a `result_validation` object. Failed validation raises an error and prevents the runner from treating that repetition as a successful measurement. These checks are sanity checks, not full row-by-row data equivalence tests.

## Result validation and publication

The runner writes a result_validation JSON object on every measured CSV row. Validation is outside the reported timing interval where possible. Before a paired summary is emitted, the CI summarizer requires all 18 rows per engine to contain workload-appropriate passing evidence. The static catalogue publisher repeats the requirement for all three repetitions of every operation. Raw recorded-observation exports preserve the evidence JSON beside its timing row. This is a result-shape check, not a full row-content equivalence audit. Legacy sessions predating the validation contract remain identifiable as legacy; they are not retroactively certified.

The workflow concurrency group uses GitHub Actions queue mode so additional benchmark runs wait rather than silently replacing an already-pending run. GitHub documents a maximum of 100 queued runs per concurrency group; a full queue rejects additional runs. This is operational protection, not a guarantee of runner availability.

### Docker byte-unit parsing

Docker-reported memory strings are converted with decimal arithmetic before scaling to integer bytes. This avoids binary floating-point rounding for large fractional-unit values; fractional bytes are truncated only at the final integer-byte boundary.


## Memory sampler implementation note

The CI wrapper keeps one `docker stats --format "{{.MemUsage}}"` stream open for the engine batch and timestamps each line as it arrives. This avoids serializing a new `docker stats --no-stream` process and daemon request with every observation. A final one-shot observation is taken after the benchmark process exits. The recorded cadence is still measured from observed line-arrival timestamps; it is not a hard real-time guarantee, and transient peaks between daemon updates may be missed. On Linux, Docker CLI memory usage subtracts cache. The sampling-mode field in the resource metadata identifies the streaming method; host-disk samples are taken on those same stream updates plus the boundary observations.


## Streaming Docker output compatibility

A failed 1M workflow on 28 December 2026 (run 52212164814) showed that the Docker stats stream can prefix a formatted memory value with an ANSI CSI cursor-position sequence (for example, `ESC[H`). The memory parser now removes ANSI CSI and non-printing terminal control characters before parsing units. This is output normalization only: the numeric value and its Docker-reported unit are preserved. Regression tests cover cursor controls, SGR colour sequences and stray non-printing bytes. A failed workflow that stops during parsing is not an empirical benchmark and its partial artifact must not be added to the results catalogue.


## Docker stats frame-control records

The streaming CLI can emit standalone terminal frame-control records such as CSI erase-line (ESC[K) between formatted memory values. These records contain no MEM USAGE / LIMIT measurement. The collector strips terminal controls and ignores a line only when nothing remains; any non-empty malformed payload still fails closed. Ignored frame updates do not increment memory or host-disk sample counts. A valid formatted observation remains the only input to the sampled peak and cadence calculation.

Docker documents stats as a live stream and supports custom Go-template output. The Linux CLI memory value is cache-adjusted; it is not the raw cgroup total. See https://docs.docker.com/reference/cli/docker/container/stats/.
