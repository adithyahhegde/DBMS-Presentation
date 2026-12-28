# DB Performance Lab

A focused classroom companion for a partial replication exercise comparing relational database workloads.

## Current implementation

There are three distinct components:

1. **Static browser dashboard:** deterministic illustrative simulation for MySQL, PostgreSQL, SQL Server and Oracle. These values are not measurements and must not be cited as empirical evidence.
2. **Experimental CLI runner:** executes six predefined SQL operations against a real PostgreSQL or MySQL database supplied by the operator.
3. **Experimental FastAPI service:** a separate API prototype with authenticated job submission, sequential engine execution, SQLite job persistence, status polling and result retrieval. It remains undeployed. The deployed AppDeploy console is the classroom launch path.

The recorded-results catalogue is updated after each validated 1M paired PostgreSQL/MySQL workflow. The dashboard defaults to the measured 1M scale; larger scales remain explicit choices subject to the manual 3M guard and disabled 5M path. Current catalogue: 20 paired 1M timing sessions; 14 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30, #31, #32, #33, #36, #37). Latest successful paired run: #37 (workflow run ID 52293901128). Its six SQL statements completed three measured repetitions on each engine, with operation-level result validation passing on all 36 measured repetitions. The run #37 3M preflight is eligible for manual trial review with 14 independent storage-observed sessions and zero screening blockers; it does not authorize or start a larger run. See [RUN_37_RESULTS.md](RUN_37_RESULTS.md) for the latest timing, memory, validation and sampling evidence; [RUN_36_RESULTS.md](RUN_36_RESULTS.md) records the preceding validated cohort. The dashboard shows the latest run separately from a cross-session descriptive comparison. Its expandable latest-run protocol section exposes the source revision, engine/driver versions, runner/container limits, warm-up and repetition policy, timing/cache boundaries, and batch-memory sampling scope from the validated catalogue rather than hard-coded display text. Each workflow's three repetitions are first reduced to one session mean; the cross-session table then reports the mean and between-session sample standard deviation across compatible workflow sessions with matching engine versions and repetition/warm-up counts. The cohort remains small and descriptive, not enough for a robust general conclusion. Complete raw results remain available in each run's 90-day GitHub Actions artifact. Do not treat these observations as a stable ranking.

## Research source and claim boundary

- [PAPER_SOURCE_NOTES.md](PAPER_SOURCE_NOTES.md) records the original article's verified methods and the lab's deviations. The [REPLICATION_MATRIX.md](REPLICATION_MATRIX.md) gives a side-by-side comparison of the paper and implemented experiment. The ScienceDirect full text was reviewed on 26 December 2026. The matching Library PDF is still a presentation deck with placeholders, not the article. Article-reported specifications must be kept separate from this lab's measurements.
- [RUN_37_RESULTS.md](RUN_37_RESULTS.md) records the latest successful real PostgreSQL/MySQL 1M cohort and its limitations. [RUN_36_RESULTS.md](RUN_36_RESULTS.md) is retained as the preceding documented cohort and sampling baseline.
- This repository's recorded catalogue contains actual PostgreSQL/MySQL Actions observations. The illustrative simulator remains synthetic. The deployed AppDeploy console starts the controlled GitHub Actions benchmark; the separate experimental FastAPI service remains undeployed.

## Public real-benchmark console

Open https://db-performance-lab-live-console-4b2v93.v2.appdeploy.ai/. No sign-in is required. The console dispatches and monitors the controlled GitHub Actions workflow, then reads the matching validated run from the results catalogue. A global single-active-run guard and five-minute cooldown limit repeated public submissions. Only the 1M paired PostgreSQL 17 / MySQL 8.4 benchmark is exposed; 3M remains manually gated and 5M remains disabled.

The backend uses the encrypted AppDeploy secret `GITHUB_ACTIONS_TOKEN`, restricted to this repository with Actions read/write permission. The token is never sent to the browser.

## Browser dashboard

- Compare illustrative scenarios for four database products.
- Select 1M, 3M or 5M target fact-table rows.
- Select four categories: simple SELECT, SELECT + JOIN, COUNT/SUM, and Write operations. The Write category exposes INSERT and UPDATE as separate measured statements. Together, the four categories expand to six separately measured SQL statements.
- In illustrative mode, inspect teaching estimates. In live mode, inspect mean, median and within-run sample CV for client-observed timings and export raw measurements; comparative labels are withheld unless both engines have three repetitions and CV ≤ 10%. Memory is explicitly shown as not measured.
- Export the current simulation as CSV; every row is marked illustrative. The recorded-results section also exports all published per-repetition timings and separately typed batch-memory, host-disk and database-storage observations with run provenance. It refuses to export a malformed or duplicate catalogue rather than silently omitting evidence.

Open index.html in a modern browser or serve the repository folder with Python's static server.

## Protected live benchmark console

A separate, sign-in protected console is deployed at https://db-performance-lab-live-console-4b2v93.v2.appdeploy.ai/. It starts and monitors the existing GitHub Actions workflow directly, so the paired PostgreSQL 17 and MySQL 8.4 service databases are provisioned for each run. It is separate from the illustrative simulation and does not use the experimental FastAPI service described below.

The console is fixed to the validated 1M-row protocol and all six SQL statements (one warm-up plus three measured repetitions each). It displays workflow progress, reads only the matching run from the validated results catalogue after a successful run, and exports the per-repetition timings. AppDeploy sign-in is required. Before dispatch is enabled, store a fine-grained GitHub token in AppDeploy's encrypted `GITHUB_ACTIONS_TOKEN` secret; restrict it to this repository with **Actions: Read and write** only. Never place the token in browser source or commit it to GitHub. The 3M manual trial and disabled 5M path are not exposed by this console.

## Real execution

- [BENCHMARK_RUNNER.md](BENCHMARK_RUNNER.md): CLI preparation, connection and measurement details.
- [BENCHMARK_API.md](BENCHMARK_API.md): API configuration, authentication, endpoints, job lifecycle and deployment constraints.
- [API_CONTRACTS.md](API_CONTRACTS.md): API contract and result provenance rules.

The CLI and API support PostgreSQL and MySQL only. The API requires engine-specific credentials configured on the server. It checks driver and credential configuration before accepting a job; actual connectivity is only tested by the worker. Its default maximum dataset scale is 1M rows. An operator may explicitly set DB_BENCHMARK_MAX_SCALE_ROWS to 3M or 5M only after verifying that the target databases and host have adequate capacity; the dashboard reads this ceiling from the health endpoint and blocks larger submissions. This setting is an operator assertion, not an automated capacity measurement or substitute for the guarded GitHub Actions 3M workflow. The API never accepts arbitrary SQL. The target benchmark schema and exact sales_order row count must already exist; API jobs do not perform destructive preparation.

The dashboard live mode submits predefined workload IDs to the API, polls the job and renders returned records. It requests three measured repetitions after one untimed warm-up per workload. COUNT and SUM remain separate in raw output and are ranked separately. SELECT/JOIN include complete client fetch, COUNT/SUM include scalar result fetch, and INSERT/UPDATE include commit. Memory is not measured. This is client-observed timing, not pure server execution time. During execution, the runner atomically writes an operation-level progress file after each warm-up and measured repetition. The API status endpoint exposes the current engine, workload, warm-up/measurement phase, repetition, completed measured repetitions and percentage. Progress is best-effort status only: it does not interrupt a running SQL statement or estimate remaining time.

The schema is a simplified synthetic customer/sales_order workload, not a full reproduction of the paper's grocery schema. Use separate disposable databases and start at 1M rows. 3M and 5M are subject to capacity checks.

## No-cost controlled benchmark run

A separate GitHub Actions workflow, `.github/workflows/benchmark-integration.yml`, runs PostgreSQL 17 and MySQL 8.4 on the same public-repository hosted runner. It is available under **Actions → Controlled PostgreSQL and MySQL benchmark → Run workflow**. GitHub currently documents standard public-repository Linux runners as 4 vCPU, 16 GB RAM and 14 GB SSD capacity; this is not a guarantee of 14 GB free space. Actual root-filesystem capacity and available bytes are measured during each run. The workflow caps each database service container at 2 vCPU and 8 GiB RAM, runs the engines sequentially, and alternates engine order by workflow run number. Automatic runs default to 1M. A manual 3M dispatch on main requires explicit confirmation, a fresh preflight with a hard minimum of three independent storage-observed sessions (currently fourteen qualify), and live disk-space checks immediately before each engine's destructive preparation; both guard reports are retained in the 90-day artifact. 5M remains disabled. Both scales use one untimed warm-up and three measured repetitions for each of the six SQL statements. 3M and 5M are not assumed feasible.

The workflow captures root/workspace filesystem and block-device diagnostics, then loads the fixed 1M-row dataset and refreshes table statistics outside timed intervals (`ANALYZE` on PostgreSQL; `ANALYZE TABLE` on MySQL), then samples each database container's peak memory and the runner root-filesystem free space once per second across the full engine batch (including warm-ups). Immediately before preparation and after the batch, it also records the exact PostgreSQL/MySQL data-volume footprint with host-side `du -sb` plus Docker's container writable-layer size. These two storage snapshots are boundary measurements, not peak usage or a query-performance metric; they are used only for cautious scale-feasibility assessment. The write-probe baseline is exactly 10,000 rows; INSERT uses a separate non-overlapping key range. The container-memory peak is a whole-engine-batch observation, not a per-query memory value. Host free space is shared runner-root headroom, not database-specific storage consumption. Docker's Linux CLI subtracts cache from its displayed memory usage. Raw CSV, engine metadata, separate resource summaries (container memory plus host root-filesystem headroom) and a validated paired summary (JSON and CSV) are uploaded as a 90-day Actions artifact. The summary reports mean, median, sample standard deviation, range and coefficient of variation for each engine/workload; it includes a per-workload mean ratio but deliberately does not calculate an overall winner. The validation step fails the workflow if either engine is missing measurements, repetitions, provenance, matching memory metadata or a valid host-disk observation copied consistently into the resource summary. A 3M run is retained as a separate artifact and is not published into the 1M cross-session catalogue. The hosted runner is ephemeral; the benchmark workflow itself does not deploy the experimental FastAPI service. The separate AppDeploy console is the public launch and monitoring surface. Exact database patch versions are recorded at runtime.

This is a same-host, constrained, sequential comparison of two engines only. It is not the paper's four-engine VM experiment, and its runner storage/OS and schema remain different.

## Live-mode requirements

The API must be deployed separately with HTTPS, a bearer token, both Python drivers and engine-specific credentials. Each target database must already contain the benchmark schema, exact requested `sales_order` row count and prepared `write_probe` baseline. The browser cannot prepare remote databases. A successful configuration probe does not prove connectivity; the worker tests the connection when a job runs. No API host or database credentials are included in this repository.

## Research scope

This is a **focused partial replication / validation exercise**, not a complete reproduction or validation of the 2025 paper:

*Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data* (2025). [Published paper](https://www.sciencedirect.com/science/article/pii/S1877050925026134), DOI: 10.1016/j.procs.2025.08.268.

See [BENCHMARK_SPEC.md](BENCHMARK_SPEC.md) for selected workloads and experimental controls. TRUNCATE is excluded from the main dashboard.

## Development and tests

The dashboard browser suite uses Playwright with Chromium to exercise simulation, CSV download, live API response handling, mode switching, the published catalogue and its independent-session summary, and a 375 px viewport. Install it with pip install playwright==1.66.1 and python -m playwright install chromium, then run python -m unittest tests.test_dashboard_browser -v. CI installs the browser and runs this suite automatically.

Run the runner contract tests:

    python -m unittest discover -s tests -v

Check the CLI:

    python -m benchmark.runner --help

Install runner drivers and API dependencies:

    pip install -r benchmark/requirements.txt -r benchmark/requirements-api.txt

Run API tests:

    python -m unittest tests.test_api -v

Run the API locally:

    uvicorn benchmark.api:app --host 127.0.0.1 --port 8000

Keep credentials in environment variables. Never commit passwords, tokens, connection strings or result files containing sensitive information.

## Project files

- index.html — browser dashboard with illustrative mode and an optional live API client; a separately deployed API is still required
- benchmark/runner.py — experimental PostgreSQL/MySQL CLI runner
- benchmark/api.py — authenticated asynchronous API prototype
- benchmark/requirements*.txt — database and API dependencies
- tests/ — runner and API contract tests
- BENCHMARK_SPEC.md — experiment scope and measurement definitions
- BENCHMARK_RUNNER.md — CLI setup and usage
- BENCHMARK_API.md — API operation and deployment limitations
- API_CONTRACTS.md — API contract and provenance rules
- Dockerfile — non-root API container with persistent-data mount and health check
- API_DEPLOYMENT.md — container deployment checklist and operational constraints
- DESIGN.md — visual direction and design review rules
- PROGRESS.md — development evidence and limitations
- appdeploy-live-console/ — deployed protected companion console source; live dispatch requires the encrypted repository-scoped GitHub Actions token in AppDeploy


## Recorded empirical results in the dashboard

The controlled benchmark workflow validates each paired run, uploads its complete raw CSV/metadata/resource artifact for 90 days, then publishes only the compact validated paired-summary.json into data/recorded-results.json on main. The dashboard's Recorded experiments section reads this static catalogue and shows the latest paired session's six operation means plus separately scoped batch-memory and host-disk observations when present. Before rendering or including a session in the cross-session cohort, the browser validates its provenance, exact engine versions, all six repetition arrays and stored means, whole-batch memory metadata against the declared container limit, and optional host-disk observations against filesystem bounds. Invalid or duplicate sessions are excluded; an invalid latest entry is reported as a catalogue error rather than displayed as empirical evidence. Each session links back to its Actions run, where the raw artifact can be downloaded. The catalogue retains the 20 newest published sessions. A failed or incomplete benchmark never reaches the publish step. This path does not use the experimental API and does not convert illustrative model values into empirical values.

The publisher requires the workflow to run on main and the repository Actions setting to permit GITHUB_TOKEN to write contents. It pushes only the data/recorded-results.json path; that path is intentionally excluded from the benchmark workflow's push trigger to avoid a benchmark loop. Publication refreshes the local branch from the newest origin/main before merging the summary, then retries a non-fast-forward race up to three times. Replaying the same workflow summary is idempotent only when its stored empirical payload matches; a conflicting duplicate is rejected. A separate .github/workflows/pages.yml assembles only the static dashboard files and deploys them with GitHub Pages. The Pages bootstrap was verified on 28 December 2026: the deployment workflow completed successfully, and the static-site/browser checks passed on the same main-branch revision. The public dashboard is available at https://adithyahhegde.github.io/DBMS-Presentation/. This publishes only the static dashboard and recorded-results catalogue; the AppDeploy console is deployed independently. The benchmark workflow remains independent.

## Comparing independent benchmark sessions

A single workflow run contains three repetitions per SQL statement. Those repetitions are not independent experiment sessions. To inspect repeatability across separate workflow runs, download each run's validated `paired-summary.json` from its Actions artifact, place the files in one local folder, and run:

```bash
python scripts/summarize_sessions.py run-5/paired-summary.json run-6/paired-summary.json --output-dir multi-session-results
```

The tool requires at least two distinct workflow run IDs and matching scale, schema and timing boundary. The dashboard applies stricter cohort matching, including exact database versions and repetition/warm-up counts. When at least two compatible sessions are available, the **Export session summary CSV** action downloads descriptive workload statistics (mean of session means, median, between-session sample SD and range), per-workload direction counts, session IDs and separately labelled batch-memory and host disk-headroom observations where present. The CSV is a derived summary, not a replacement for the raw per-repetition Actions artifacts. It aggregates each session's per-workload mean (not the raw repetitions), reports between-session spread and counts how often each engine had the lower session mean. Batch-memory observations remain attached to their own sessions and are not averaged into per-query memory. The output is descriptive, not a significance test or a universal ranking. The tool does not download Actions artifacts; obtain those through the workflow run's Artifacts section.


The independent-session CLI also writes `multi-session-resources.csv`. This companion file contains one row per engine/session/resource observation and keeps `batch_memory` distinct from `host_disk_headroom`; values are raw bytes with explicit units, sample counts and measurement scopes. Legacy sessions without disk instrumentation remain usable and simply contribute no host-disk row.


## Larger-scale feasibility gate

Automatic hosted runs remain 1M-only. After each successful publication, the workflow generates 3M and 5M read-only preflight reports and includes them in the same 90-day artifact. The preflight screens whether a larger trial merits manual review:

```bash
python scripts/assess_scale_feasibility.py --target-scale 3000000
```

It requires three independent paired sessions with database-specific storage, host-disk observations and matching normalized runner profiles for both engines. It checks exact engine versions and uses the lowest historically observed root-filesystem free-space value as its screening basis with a fixed 4.2 GB operational reserve. GitHub's 14 GB SSD specification is capacity, not guaranteed free space. Root filesystem total is diagnostic context; the live guard remains mandatory before each engine. The linear screening estimate never launches a benchmark or enables a larger scale. See [SCALE_FEASIBILITY.md](SCALE_FEASIBILITY.md). Current catalogue: 20 paired 1M timing sessions; 14 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30, #31, #32, #33, #36, #37). Latest successful paired run: #37 (workflow run ID 52293901128). The run's six SQL statements completed three measured repetitions on each engine, with operation-level result validation passing on all 36 measured repetitions. Its 3M preflight is eligible for manual trial review with 14 independent storage-observed sessions and zero screening blockers; it does not authorize or start a larger run. See [RUN_37_RESULTS.md](RUN_37_RESULTS.md) for the latest timing, memory, validation and sampling evidence. No 3M experiment has run. 5M remains unavailable for execution.


## Within-run comparison rule

The latest-run and optional live comparison show descriptive means and medians, but only label one engine lower when both engines have exactly three successful measured repetitions and each engine's sample coefficient of variation (sample standard deviation ÷ mean × 100) is at most 10% for that SQL statement. If either side exceeds 10%, the dashboard shows the means and CV values but withholds the comparative label. The 10% cutoff is a conservative dashboard display rule chosen for this project; it is not from the paper, is not a hypothesis test, and does not establish statistical significance. Raw repetitions remain exportable for independent inspection.


Published empirical-summary integrity: before a recorded session is rendered or exported, the browser recomputes mean, median, sample standard deviation, minimum, maximum and sample CV from the raw repetition values and rejects any mismatch at the documented publication precision. This guards against internally inconsistent catalogue summaries; raw workflow artifacts remain the primary evidence.
