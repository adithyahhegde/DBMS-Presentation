# Progress log

## 2026-12-24 — First anti-slop redesign pass

### Completed
- Inspected the existing repository and the previous `index.html` before changing it.
- Reworked the interface from a generic dark, rounded-card dashboard into an editorial lab-notebook layout with a warm paper canvas, restrained green/rust palette, deliberate typography and a control rail beside the results.
- Kept the core teaching workflow: choose dataset size, choose SQL operation, select RDBMS platforms, run a browser-side simulation, inspect a chart and result table.
- Replaced a category-connecting line chart with horizontal bars, which better represent categorical database comparisons.
- Added clear simulation disclaimers and explicit separation between the simulator and the published paper.
- Added `DESIGN.md` to document visual direction, product-specific decisions and a review checklist.
- Updated `README.md` with run instructions, research context and evidence limitations.

### Design references consulted
- wpgaurav/design-slop: surface treatment, layout hierarchy, data truthfulness, interaction states, responsive behavior and accessibility.
- agshinrajabov/no-slop-design: research the audience and make intentional product-specific design choices.
- samber/cc-skills frontend-design-deslop: design tokens, typography, layout, motion and accessibility discipline.

### Current limitations / next work
- The simulator still uses synthetic illustrative values and is not connected to real database servers.
- Add a methodology panel explaining the model assumptions in plain language.
- Add a repeat-run or variability view only if it helps explain simulation uncertainty without implying empirical measurements.
- Validate JavaScript syntax and browser behavior; add a small smoke-test workflow.
- Check keyboard navigation, mobile widths, zoom, contrast and chart/table agreement.
- Verify the published paper's exact experimental setup and results before adding any paper-specific comparison or result annotation.


### Validation performed in this turn
- Re-fetched the committed `index.html` from GitHub.
- Parsed the inline JavaScript with the JavaScript engine: passed.
- Checked required control/result element IDs: all present.
- Checked duplicate HTML IDs: none found.
- GitHub Actions smoke-check workflow was added; no workflow run was returned yet, so CI is not claimed as passing.


## 2026-12-24 — Deterministic simulation and model transparency

### Completed
- Inspected the current `main` branch, including the simulator, documentation and existing CI workflow, before editing.
- Removed random jitter from the illustrative calculation. Identical settings now produce identical values, so a re-run cannot imply measured run-to-run variability.
- Added a keyboard-operable native disclosure explaining the baseline values, operation/database multipliers, dataset scaling exponents and important omitted real-world factors.
- Updated the on-page version marker and README/DESIGN notes to make reproducibility and the limits of the model explicit.

### Validation and design review
- Existing GitHub Actions smoke-check workflow had two successful runs before this change; this is historical evidence, not a result for the new commit.
- The current design keeps the editorial lab-notebook structure, uses a horizontal bar chart for categorical comparison, and preserves the table as a text alternative. The new methodology content is progressively disclosed rather than placed in another card.
- This turn did not include a real browser session, screen-reader test, visual viewport capture, or measured performance profile. Those remain unverified.
- No live database execution or empirical benchmark was added.


## 2026-12-24 — Run validation and failure-state handling

### Completed
- Re-inspected the current default-branch repository, including the simulator, design notes, progress log and smoke-check script, before editing.
- Removed the artificial 420 ms delay. A browser-only deterministic model should not simulate network latency or imply a server-side benchmark is running.
- Added a minimum-two-systems validation message and finite/positive result checks before rendering.
- Added an announced run-status region and a failure path that clears the chart/table rather than leaving stale output visible.
- Used a `finally` path to restore the run button if calculation or rendering throws.
- Kept model values labelled illustrative; no paper result or empirical claim was introduced.

### Evidence and limitations
- The existing static smoke-check script validates required controls, disclaimer text, results table and JavaScript syntax. It does not run a browser or exercise DOM states.
- Source-level validation is not a substitute for browser, screen-reader, 200% zoom or mobile viewport testing.
- The chart has an accessible name with values, and the adjacent result table provides the exact values as a non-visual alternative. This aligns with current accessible-dashboard guidance recommending multiple pathways to the same information.
- No live RDBMS execution, benchmark measurement or deployment was added.


### Follow-up validation on this commit
- Re-fetched the final `index.html` and parsed the inline JavaScript with the JavaScript engine: passed.
- Checked duplicate IDs, live status region, reduced-motion rule, selection validation, error-state copy and removal of the artificial timer: passed.
- Exercised the pure calculation function across all 4 database systems × 5 operations × 4 dataset sizes (80 combinations): every result was finite and positive, and repeated inputs returned identical values.
- GitHub Actions run #11 for commit `475506afd105e8ad896ceadfb356d0fa1d7f59e0` was still in progress when checked; CI is not yet claimed as passing.


## 2026-12-24 — Focused workload scope and experiment contract

### Completed in this batch
- Reworked the dashboard selector to focus on four workload categories: read (simple SELECT), relational (SELECT + JOIN), analytical (COUNT/SUM), and write (INSERT and UPDATE).
- Reduced the dataset-size choices to 1M, 3M and 5M rows.
- Removed TRUNCATE from the main demonstration and made the selected-scope disclosure visible before the controls.
- Updated the dashboard language to say focused partial-validation companion and to keep the simulated/illustrative status explicit.
- Added `BENCHMARK_SPEC.md` defining workload intent, scale interpretation, repetition plan, timing boundaries, memory caveat, write-test reset procedure, environment controls and result metadata.
- Added `API_CONTRACTS.md` describing a future asynchronous live-run API, validation, result records and security requirements. It is explicitly marked as planned, not implemented.
- Updated README and design notes to separate the present simulation from the intended empirical experiment.

### Validation status
- Source-level static checks are being expanded to enforce the agreed scope and prevent TRUNCATE from reappearing in the primary selector.
- No live database execution, cloud deployment or empirical result was added in this batch.



## 2026-12-24 — Reproducible simulation export and metric clarification

### Completed
- Added a single CSV export action for the currently displayed simulation. The export carries a run number, timestamp, selected fact-table scale, workload, engine, modelled execution time, relative ratio, illustrative memory estimate and rank.
- Embedded an explicit `result_type=illustrative_simulation` marker in every exported row so the file cannot be mistaken for a database measurement without ignoring its provenance field.
- Clarified the result table's memory heading as an illustrative estimate, not measured process or host memory.
- Corrected a duplicated KPI label so both headline time values have distinct meaning.
- Extended the static smoke checks to require the export action, provenance marker, CSV creation path and explicit memory label.

### Evidence and limitations
- The export is a client-side download of model output only. It is not a raw benchmark result and does not imply a backend or database connection.
- The CSV path is source-checked and JavaScript syntax-checked by the repository smoke script. A real browser download test remains pending.
- Live database execution, cloud deployment and empirical memory measurement remain unimplemented.



### CSV export verification correction
- A follow-up source inspection found the CSV row separator was escaped one level too far, which would have produced literal backslash characters instead of line breaks. Corrected the emitted JavaScript string and strengthened the smoke check to guard the CRLF separator. The earlier static syntax check alone would not have caught this behavioural issue.


## 2026-12-24 — First real-execution harness

### Completed
- Added an experimental Python CLI for PostgreSQL and MySQL using their native Python drivers.
- Added deterministic synthetic data preparation for a simplified customer/sales_order schema, with 1M/3M/5M target fact-table scales.
- Implemented six separately measured statements: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. SELECT/JOIN include full client fetch; writes include commit.
- Added write-test reset and affected-row verification outside the timed interval.
- Added per-repetition CSV output and JSON environment metadata. Actual successful driver runs are labelled empirical_client_observation.
- Deliberately left memory observations null rather than inventing a cross-engine memory metric.
- Added unit tests and a GitHub Actions workflow for the runner contract.
- Added BENCHMARK_RUNNER.md with setup and usage guidance.

### Not yet verified
- No database instance was available in this development run, so no empirical benchmark was executed.
- The dashboard does not yet invoke the CLI or consume its result files.
- No public backend or deployment was added. The CLI still requires a database endpoint and credentials supplied by the operator.
- No live database integration test has run. GitHub Actions run status must be checked after workflow dispatch completes.
- The generated schema is intentionally simplified and must not be described as an exact reproduction of the paper schema.
- Memory is not measured. A future implementation must choose a documented source and avoid cross-engine ranking unless comparable host-level measurement is possible.


## 2026-12-24 — Runner safety and reproducibility metadata (spec 1.1)

### Completed
- Re-inspected the current runner, tests, CLI documentation, API contract, focused experiment specification and static dashboard before changing the implementation.
- Added an explicit destructive-operation acknowledgement: `--prepare` now exits before opening a database connection unless `--allow-destructive-prepare` is also supplied. This matters because preparation drops same-named tables.
- Expanded run metadata to record database server version, Python driver version, logical CPU count, table row counts, write batch size, cache/warm-up policy and the SELECT/JOIN ordering detail.
- Incremented the experiment specification version to 1.1 and documented the changed safety and measurement disclosures.
- Added a unit test proving the destructive-prepare guard fails before connection creation.
- Updated README and runner instructions with the new explicit acknowledgement flag.

### Research/design review
- Rechecked the current Design Slop symptom catalogue: avoid generic callout/card treatments, keep one primary action, and test the actual workflow rather than screenshot composition. The existing lab-notebook layout already follows a restrained hierarchy; no cosmetic redesign was warranted in this batch.
- Rechecked no-slop-design's research-before-style approach and frontend-design-deslop's requirement to design complete component states and accessibility rather than add decorative elements. The next UI work remains gated on a real backend contract and real run states.

### Verification and remaining limitations
- Added a regression test, but this environment did not provide a local database instance or an executed Python test result in this run. Do not claim live database validation or passing CI until GitHub Actions confirms it.
- Metadata now makes cache policy explicit, but cache state is still uncontrolled. The runner remains a single-client CLI, not a hosted API.
- Memory remains unmeasured. PostgreSQL/MySQL live end-to-end runs, browser-to-runner integration, deployment and cross-engine same-host comparability remain outstanding.


## 2026-12-24 — Authenticated asynchronous benchmark API milestone

### Implemented
- Re-inspected the current main-branch runner, test suite, CLI instructions, API contract, dashboard and latest commit before starting this batch.
- Added an experimental FastAPI service with authenticated job submission, status polling, result retrieval and a non-sensitive health endpoint.
- Added an engine configuration endpoint for PostgreSQL and MySQL. It reports driver and credential configuration only; it does not claim that the remote database is reachable.
- Added fixed allowlists for engines, scales and workloads. Unknown request fields (including arbitrary SQL) are rejected.
- Added one in-process worker that runs selected engines sequentially through the existing CLI, stores job state/results in SQLite and reports completed/partial/failed outcomes.
- Added engine-specific server environment variables so each worker subprocess receives only its selected engine's DB connection settings.
- Added API contract tests for authentication, request validation, arbitrary-SQL rejection, preconfigured-engine requirements, premature-result protection and truthful partial results.
- Added API dependencies, a container build file and an API-specific GitHub Actions workflow.
- Updated README, API contract and CLI documentation to distinguish the implemented API from the still-static dashboard.

### Important limitations
- The API is not deployed; the Dockerfile is only a build recipe.
- The browser dashboard is not connected to the API. It continues to display illustrative values only.
- No PostgreSQL or MySQL server was available for this development batch, so no live database job or empirical measurement was executed.
- API engine availability is a configuration probe, not a connectivity check.
- The API requires a pre-created schema and exact row count. It deliberately does not run destructive table preparation.
- The job worker is single-process/in-memory with SQLite persistence. It is not a distributed queue and does not recover queued/running jobs after a process crash.
- Authentication uses a bearer token; public deployment still requires HTTPS, exact CORS allowlists, persistent storage, rate limits, quotas, token rotation and process supervision.
- Memory remains unmeasured.

### Verification
- Added a separate API test workflow. CI execution evidence is pending; do not claim the tests passed until the workflow result is confirmed.
- No live engine, browser integration, cloud deployment or public endpoint is claimed.


### Follow-up verification and review
- GitHub Actions run for the combined runner/API workflow completed successfully: [run 51550912104](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51550912104). All discovered runner and API contract tests passed; CLI help and API OpenAPI import checks passed.
- Static site checks also completed successfully: [run 51550912174](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51550912174).
- An earlier API-workflow attempt failed because the original runner test workflow discovered the new API tests without installing FastAPI. The workflow was corrected to install the API test dependencies before running full test discovery; the subsequent combined workflow passed.
- Rechecked the current upstream design references: Design Slop's symptom catalog and before/after examples; no-slop-design's research-before-composition and token/platform rules; and frontend-design-deslop's strategy-first dashboard guidance. No visual changes were warranted in this backend-focused batch.
- Checked FastAPI's official background-task guidance. It notes that heavier or multi-process work may need a separate queue/worker system; this implementation is deliberately documented as a single-process prototype, not a production job platform.
- This CI validates API contracts with mocked runner execution. It does not prove real database connectivity, empirical benchmark results, production security or deployment readiness.


## 2026-12-24 — Browser-to-API live execution path

### Implemented in this batch
- Added an execution-source selector. Illustrative mode remains the default; live mode reveals API URL and bearer-token fields.
- Added a browser client that checks API health and engine configuration, restricts live runs to PostgreSQL/MySQL, submits predefined workload IDs, polls asynchronous progress and renders returned measurements.
- Kept COUNT and SUM as separate timed operations and ranks each only against the same operation on the other engine.
- Added raw measurement CSV export for live runs. Result rows retain empirical provenance and show memory as not measured.
- Added Node tests for request validation, workload aggregation/ranking and CSV provenance/escaping; wired them into static CI.
- Expanded methodology documentation with material deviations from the paper's schema, query shape, stored-procedure writes, engine matrix, scales, cold-start protocol and memory measurement.

### Verification and limits
- Final milestone CI passed: static smoke checks, JavaScript syntax, 5/5 live-client Node tests, 7/7 API tests, 13/13 runner/API tests, CLI help and API import/OpenAPI generation.
- No API endpoint or database credentials are configured. No live database job was run.
- The API remains an experimental single-process service with SQLite job persistence and is not deployed.
- The browser live path is implemented but cannot be exercised end-to-end until an API host and both prepared database targets exist.
- Memory remains unmeasured; no live memory ranking is displayed.
- No browser automation or rendered screenshot is available in this run; source and unit tests do not establish visual or cross-origin runtime correctness.


### Final verification record

Final consolidated milestone commit passed all three GitHub Actions workflows: [static site checks](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51560257411), [API tests](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51560257412), and [runner/API tests](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51560257406). No real DB credentials were available, so these are contract/unit/CLI checks, not a live database benchmark.


## 2026-12-24 — Worker reliability, secret isolation and live-client contract tests

### Inspected before changes
- Rechecked latest main commit, dashboard live client, API, CLI runner, Python tests, CI workflows, experiment specification and README.
- Confirmed live-client mapping preserves separate COUNT/SUM statements and per-workload ranking. No API host or real DB connection is configured.

### Implemented
- Explicitly close SQLite connections; enable WAL and bounded busy timeout.
- Recover queued/running jobs after service restart by marking them failed with a warning rather than silently leaving them stuck or replaying possibly partial writes.
- Persist unexpected worker setup/execution failures and executor submission failures.
- Convert subprocess timeout to a bounded job error.
- Pass only selected engine credentials to the benchmark child process; strip the other engine's credentials, API token, CORS settings and inherited generic DB credentials.
- Bound diagnostics and redact configured database passwords before storing job errors.
- Add Node contract tests for category-to-workload mapping, COUNT/SUM separation, mean/ranking, no false winner with one engine, and CSV escaping/provenance.
- Extend main CI to run Python and Node tests.
- Document worker restart and credential isolation behaviour.

### Verification boundary
- CI contract tests use mocked runner execution; they do not prove real PostgreSQL/MySQL connectivity or empirical timing.
- Browser visual testing, hosted API and live database execution remain outstanding.


### CI evidence for this batch
- Main benchmark/API workflow passed: [run 51562015406](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51562015406). Python test output: **17 tests passed**; CLI help and OpenAPI generation passed.
- Static dashboard workflow passed: [run 51562015467](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51562015467). Static/live client validation and live-client contract tests passed.
- Corrected the README project-file description so it accurately says the browser has an optional live API client; the API still needs separate deployment.
- Official FastAPI documentation was reviewed. It distinguishes small in-process background tasks from heavier work that benefits from a separate task queue; this service remains explicitly a single-process prototype, not a durable queue: https://fastapi.tiangolo.com/tutorial/background-tasks/.


## 2026-12-24 — Browser-level dashboard verification and mode-state integrity

### Completed
- Inspected the current main head, dashboard, live client, existing smoke checks, CI workflow, runner/API contracts and current research scope before changing code.
- Fixed a trust-critical state issue: switching between illustrative and live modes now clears prior results, chart, metrics and export availability. A simulation can no longer remain visible under live-mode labels, or vice versa.
- Locked the execution mode and workload controls while a live job is in progress. This prevents a user from changing the selected mode while an asynchronous job is still returning results.
- Added a Chromium browser suite covering simulation rendering, CSV download and provenance, mode-switch clearing, mocked live API submission/poll/result rendering and raw CSV export, plus a 375 px page-overflow check.
- Extended the static-site workflow to install Playwright 1.66.1/Chromium and execute the browser suite on pushes and pull requests.

### Research and feasibility re-check
- Re-read the published paper's methodology and workload sections. It uses isolated VirtualBox VMs with 2 vCPU, 8 GB RAM and 60 GB storage, host-only networking, separate Linux VMs for Oracle/MySQL/PostgreSQL and a Windows VM for SQL Server; the paper describes 1M–5M in 1M increments and three runs, including two-LEFT-JOIN and stored-procedure write workloads. Our implementation remains a materially narrower partial replication.
- Rechecked current Neon Free limits: 1 GB Postgres storage per project, 100 CU-hours/month and 5 GB egress/project. This is not enough evidence to claim the existing 1M–5M full-fetch experiment is safely supported on a free remote database. No free hosted benchmark stack was provisioned.
- Rechecked memory documentation: MySQL Performance Schema exposes instrumented allocation summaries; PostgreSQL EXPLAIN supports a MEMORY option in current docs. These are engine-specific scopes and do not establish a single comparable cross-engine memory metric. Memory therefore remains unmeasured and is not fabricated.

### Validation boundary
- The new browser suite has been added but its GitHub Actions run is pending; no browser test is claimed as passing until the run completes.
- The mocked live flow verifies UI/API contract handling only. It does not connect to a real database.
- No live benchmark, database host, API deployment or empirical result was created in this batch.


### Browser-test failure and correction
- The first Chromium run exposed an overly strict assertion about engine ordering. The UI intentionally submits the checked-engine order (MySQL before PostgreSQL), while the test had assumed the reverse.
- Corrected the test to assert the required engine set, not a presentation-dependent order. The other three browser checks passed on the first run: simulation/export, stale-result clearing, and mobile page overflow.
- The corrected test is committed; its rerun is pending. No pass is claimed yet for the complete browser suite.


### Final verification — corrected browser suite passed
- Static/dashboard workflow run 51568442191 completed successfully. All four Chromium tests passed: mocked live request/results/export, 375 px overflow, simulation CSV provenance, and stale-result clearing on mode changes.
- API workflow run 51568442227 completed successfully.
- Runner/API/live-client workflow run 51568442209 completed successfully: Python suite reported 21 tests, OK, with the four browser tests intentionally skipped because that job does not install Playwright; the dedicated browser job ran them separately. The Node live-client suite passed all five tests.
- The earlier browser assertion failure was test-only (engine checkbox order), corrected to compare the required engine set. The rerun passed.
- These checks establish browser behavior against a mocked API, not live database connectivity, memory measurement, or deployment.


## 2026-12-24 — No-laptop paired-engine execution path

### Completed in this batch
- Inspected the current main branch, latest commit `9f51b7c91526b066aecf420c2b09d064149f02eb`, runner, API, dashboard, tests, specification, documentation and Actions workflows.
- Rechecked the published 2025 paper on ScienceDirect. Its abstract confirms four engines and controlled-VM comparison across 1M–5M records using execution time and memory. The project remains a focused partial replication.
- Checked current official GitHub-hosted runner limits and service-container documentation. Public repositories currently receive standard 4-vCPU / 16-GB / 14-GB runners at no charge. The new workflow caps each DB container at 2 vCPU / 8 GiB and runs PostgreSQL/MySQL sequentially on the same host.
- Added an opt-in, workflow-dispatchable GitHub Actions experiment using PostgreSQL 17 and MySQL 8.4, 1M rows, one untimed warm-up and three measured repetitions for SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. Engine order alternates between workflow runs.
- Added a Docker memory sampler that records peak database-container memory across the complete engine batch, plus sample count, interval, container limit, runner resources, source revision and exact DB version. This is batch-level memory context, not per-query memory.
- Added unit tests for Docker memory parsing and warm-up exclusion. Updated the benchmark specification, runner guide and README with the hosted-runner method, limitations and artifact retention.

### Research and design references checked
- ScienceDirect paper DOI 10.1016/j.procs.2025.08.268.
- GitHub-hosted runner specifications and service-container documentation.
- Docker `docker stats` documentation; Linux CLI usage subtracts cache.
- DBMSBenchmarker dashboard and options docs: preserve raw run data, expose underlying CSV, separate warm-ups from measured runs, and retain configuration and run dimensions.
- wpgaurav/design-slop: read `SKILL.md`, symptom catalogue and before/after examples. Applied the advice to avoid fabricated proof, card soup, multiple primary actions and decorative additions.
- agshinrajabov/no-slop-design: read its skill and existing design direction; retained the current product-specific lab-notebook system rather than introducing another visual language.
- samber/cc-skills frontend-design-deslop: reviewed strategy-first design, full component state matrix, accessibility and dashboard-specific information density. No cosmetic redesign was warranted.

### Verification status
- Added unit tests for memory parsing and warm-up exclusion. They will run in the benchmark CI workflow.
- The new GitHub Actions workflow is intended to trigger on its addition to main and can also be started manually. A successful workflow run and a downloadable empirical artifact have not yet been observed at the time of this commit.
- The real 1M-row DB execution is therefore **implemented but not yet verified**. No benchmark result, engine winner, or 3M/5M capacity claim is made.
- API mode still cannot measure remote database memory. The dashboard does not yet ingest the GitHub Actions artifact automatically.
- This workflow is ephemeral and does not deploy the API. Its 2-vCPU/8-GiB database containers run on a 4-vCPU/16-GB/14-GB hosted runner; OS, storage and engine versions differ from the paper.


## 2026-12-24 — Live-run debugging and regression correction

- The first real MySQL attempt reached the INSERT workload and exposed a genuine primary-key collision: measured INSERT reused the baseline key range. The measured rows now use IDs `write_rows + 1` through `2 * write_rows`, with the baseline reset outside the timed interval.
- Added a regression test asserting the two key ranges do not overlap. The first test revision had an incomplete fake cursor fixture; CI exposed this and the fixture was corrected.
- The runner now prepares exactly the configured 10,000-row write-probe baseline and refreshes query statistics after data load using PostgreSQL `ANALYZE` or MySQL `ANALYZE TABLE`, outside measured timings.
- Latest unit/API/live-client CI at commit `b9deb16a9feb30876f97bc678875af336fcbff25`: Python suite reported 27 tests, OK (4 browser tests skipped in this job because browser tests run separately); live-client suite passed. The separate browser workflow is also passing.
- A fresh paired-engine 1M workflow has been triggered for commit `b9deb16a9feb30876f97bc678875af336fcbff25`. The earlier integration attempt is still being inspected; no measurements are yet accepted as final evidence.


## 2026-12-24 — MySQL statistics-refresh correction

- The first paired 1M run on commit `a56bdcc7c928d1556d1434ed8232c81fe4963334` completed against both real engines and produced an Actions artifact, confirming that the no-laptop architecture can execute the full workload set. Its raw artifact was inspected, but it is exploratory only: the metadata had not yet recorded the warm-up policy and the data-preparation baseline/statistics refresh were subsequently tightened. Do not use it as the accepted final dataset.
- The next run using the improved preparation failed on MySQL because `ANALYZE TABLE` returns a result set; Connector/Python requires that result to be consumed before the next commit. The runner now drains that result set, with a regression test.
- Memory metadata now distinguishes workspace filesystem capacity from the documented runner SSD specification, records runner image details, workflow run ID/number/attempt and engine order. Engine order now alternates using the workflow-specific run number, not the global run ID.
- A fresh paired-engine workflow is triggered by this fix. No timings from the failed run are accepted.


## 2026-12-24 — First completed paired 1M experiment and validated summary pipeline

### Repository and evidence inspected
- Latest main head before this batch: `7e37a1eb205d58a3ffba0fc37c7c844f7b001edf`; latest commit history included the real-run fixes and a successful paired-engine workflow run.
- Inspected successful Actions run [51580121165](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51580121165), its job log and artifact [17766045734](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51580121165/artifacts/17766045734). The job completed successfully and uploaded six files for both real DB containers.
- Downloaded and inspected the artifact. It contains 18 completed measurement rows for MySQL and 18 for PostgreSQL, one untimed warm-up and three measured repetitions for each of SELECT, JOIN, COUNT, SUM, INSERT and UPDATE. The metadata records PostgreSQL 17.12 and MySQL 8.4.13, 1,000,000 sales_order rows per engine, 5,000 customers, 10,000 write-probe baseline rows, engine order, source revision, runner details and exact memory sampling scope.
- The run used the same ephemeral GitHub-hosted runner, 4 logical CPUs and 16 GB host RAM, with each database container capped at 2 CPUs and 8 GiB. MySQL ran first, then PostgreSQL. Cache state was not controlled.

### Implemented in this batch
- Added `scripts/summarize_ci_benchmark.py` to validate paired run completeness, provenance, timing boundaries, repetitions, row counts and batch-memory metadata before producing any comparison.
- Added JSON and CSV summaries with mean, median, sample standard deviation, range, coefficient of variation and descriptive per-workload mean ratios. It does not compute an overall winner.
- Added five tests for valid paired output and rejection of missing repetitions, failed measurements, provenance mismatch and memory metadata mismatch.
- Updated the controlled workflow to run validation before artifact upload and retain the complete output for 90 days.
- Updated README, runner instructions and the benchmark specification to describe the validation gate and summary interpretation.

### Exploratory observations from run 5 (not a stable conclusion)
- In this one run, PostgreSQL had lower arithmetic mean timings for SELECT, JOIN, COUNT and SUM; MySQL had lower mean timings for INSERT and UPDATE. These are per-workload observations only, not a universal engine ranking.
- The single-run means were: SELECT 696.186 ms PostgreSQL / 1,833.337 ms MySQL; JOIN 803.616 / 1,736.265 ms; COUNT 20.854 / 70.623 ms; SUM 58.805 / 112.912 ms; INSERT 170.337 / 66.456 ms; UPDATE 71.555 / 28.446 ms.
- Whole-engine-batch peak container memory observations were 149.6 MiB PostgreSQL and 572.1 MiB MySQL, sampled at one-second intervals. These include preparation, warm-ups and all workloads; they are not per-query memory.
- PostgreSQL UPDATE had high spread in this run (29.943–122.073 ms) and SUM also varied (38.870–70.514 ms). This reinforces the need for repeated full paired sessions before drawing conclusions.

### Verification boundary
- The new summarizer and its five tests passed locally against generated fixtures.
- The summarizer also validated the downloaded successful run-5 artifact and produced JSON/CSV summaries.
- The workflow change will trigger a new real paired-engine run and CI; those results are pending until GitHub Actions completes.
- No 3M/5M run is claimed. No live API deployment or dashboard artifact ingestion was added. The current browser dashboard remains simulation by default; the Actions experiment is a separate manual workflow.
- This remains a focused partial replication, not a full reproduction or validation of the paper.


### Final verification — paired-run validation pipeline completed

- Commit 6f4a8f72c77e02da7abdb83dd8e3b3725662b2cb triggered the new summary validation, Python/API/live-client CI, and browser checks.
- Controlled real database workflow [51583128233](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51583128233) completed successfully. Both real service containers completed the six workloads × three measured repetitions after one untimed warm-up. The new validation step passed and generated both summary files.
- Downloaded and inspected artifact [17765884664](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51583128233/artifacts/17765884664). It contains eight files: two raw CSVs, two metadata JSONs, two resource JSONs, and paired-summary JSON/CSV. It is retained until 2027-03-24.
- Run 6 used PostgreSQL 17.12 and MySQL 8.4.13, with the same recorded runner image, OS and per-container limits as run 5. Engine order was reversed: PostgreSQL first, MySQL second.
- Run 6 per-workload means (PostgreSQL / MySQL): SELECT 695.986 / 1,829.652 ms; JOIN 812.268 / 1,707.670 ms; COUNT 29.901 / 61.842 ms; SUM 53.119 / 110.302 ms; INSERT 223.837 / 57.038 ms; UPDATE 25.035 / 38.162 ms.
- Batch-level peak container memory was 145.0 MiB for PostgreSQL and 575.1 MiB for MySQL. This includes preparation, warm-up and all measured workloads; it is not a per-query memory measure.
- Across the two paired sessions now inspected, PostgreSQL had lower mean timings for SELECT, JOIN, COUNT and SUM in both sessions; MySQL had lower INSERT mean in both. UPDATE changed direction between sessions. This is a descriptive pattern from two sessions only, not a stable winner or general recommendation.

### Automated checks on commit 6f4a8f7

- Runner/API/live-client workflow [51583128240](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51583128240) passed. Python discovery reported 33 tests, with the four Playwright browser tests skipped in that job by design; the other 29 tests passed. Node live-client suite passed 5/5.
- API workflow [51583128289](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51583128289) passed.
- Browser workflow [51583128544](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51583128544) passed all four Chromium checks: simulated CSV provenance, stale-result clearing, mocked live API submission/results/export, and 375 px page-overflow check.
- The real-engine integration workflow passed on the same commit and produced the artifact above. This is the first successful run of the new summary-validation step.
- No deployment was performed. Repository metadata reports GitHub Pages is not enabled; the FastAPI service remains undeployed. The dashboard still does not automatically ingest Actions artifacts.

### Benchmark dashboard practice review

- Rechecked current DBMSBenchmarker documentation for experiment result folders, raw CSV drill-down, per-query/run statistics, explicit warm-up exclusion, result-set checks and synchronized hardware monitoring. Applied the parts that fit this small study: preserve raw rows, show per-workload summary statistics and variability, separate warm-ups, and keep the resource metric's scope explicit. We deliberately did not copy its multi-panel dashboard because this project has only six fixed tests and a classroom-scale decision task.
- Re-read the current design references: wpgaurav/design-slop skill, symptom catalogue and before/after examples; agshinrajabov/no-slop-design; and samber/cc-skills frontend-design-deslop. No UI redesign was warranted for this backend/evidence milestone; the existing compact lab-notebook direction remains preferable to a new card-based dashboard.

### Remaining limitations

- Only two full paired sessions have been completed at 1M rows. 3M/5M remain untested and are not enabled in the hosted workflow.
- One run per engine per session, one client, no controlled cold-cache reset, and vendor default settings differ. The two runs are not enough for broad or statistically strong conclusions.
- Memory is sampled once per second for the entire engine batch; short peaks between samples may be missed. The metric is container-level and not attributable to a specific query.
- The 2025 paper's four-engine grocery schema, exact workloads and cold-start protocol are not reproduced. This remains a focused partial replication / validation exercise.


## 2026-12-24 — Independent-session analysis

### Completed
- Inspected the current default-branch head (`fb7fddd`), recent commit history, current controlled workflow, runner, paired-summary validator, existing tests and research/design documentation before making changes.
- Added `scripts/summarize_sessions.py` to combine validated summaries from separate workflow runs. It requires distinct workflow run IDs, the same 1M scale, schema, timing boundary, engine pair and all six workloads.
- The aggregation unit is the per-session workload mean. Three repetitions within a workflow are not misrepresented as three independent sessions. Outputs include mean/median/range and between-session sample standard deviation, plus the count of sessions where each engine had the lower mean.
- Preserved batch-memory observations separately by workflow; no per-query memory is inferred and no p-value or overall winner is generated.
- Added tests for valid aggregation, one-session rejection, duplicate-run rejection, scale mismatch and incomplete workloads.
- Updated README, runner instructions and benchmark specification with the workflow-artifact download and aggregation procedure.

### Evidence and limitations
- The new five-test suite passed locally with Python unittest discovery (5 tests, OK). The first invocation used module syntax but the repository has no `tests` package initializer; switching to the documented discovery command resolved the invocation issue. No product-code failure occurred.
- A subsequent correction to the expected fixture mean is included in the repository test file; CI must verify the committed version.
- This analysis uses previously validated paired-summary files. It does not add new database measurements or claim new engine results.
- No 3M/5M execution, API deployment, public dashboard deployment, or browser UI change was performed.
- The current hosted path remains 1M rows, PostgreSQL 17 / MySQL 8.4, sequential same-runner execution, one warm-up and three measured repetitions. Batch memory remains a one-second sampled whole-engine-batch peak.

### Research/design review refreshed
- GitHub's current runner documentation says standard public-repository `ubuntu-latest` runners are 4 vCPU / 16 GB RAM / 14 GB SSD and free/unlimited; the workflow separately caps each DB service container at 2 vCPU / 8 GiB. This does not mean the full host resources are allocated to each DB container.
- DBMSBenchmarker documentation stores per-run execution and transfer timings, supports equal run counts and randomization, and can compare result sets; the present project borrows raw-run retention and session-level repeatability discipline but does not claim equivalence to that broader framework.
- Reconsulted wpgaurav/design-slop (SKILL.md, symptom catalog and before/after examples), agshinrajabov/no-slop-design and samber/cc-skills frontend-design-deslop. This backend analysis milestone did not warrant a dashboard redesign; the existing compact lab-notebook interface was left unchanged.


## 2026-12-24 — Recorded empirical results dashboard integration

### Completed
- Added a strict publisher that accepts only the validated paired empirical summary record type, verifies both engines, all six measured operations and batch-memory metadata, rejects duplicate workflow IDs and retains the 20 newest sessions.
- Added a static data/recorded-results.json catalogue. It starts empty; no historical result values were fabricated or copied into it.
- Added a dashboard section that fetches the catalogue, displays the latest validated six-operation comparison and whole-batch memory observations, and links to the source Actions run and its raw artifact.
- Extended the controlled benchmark workflow to publish the catalogue only after successful validation and artifact upload. It updates the latest main branch before committing, preventing a non-fast-forward race with other repository commits. Publishing is restricted to runs on main.
- Added Python publisher tests and Node renderer tests. Extended CI path filters to include scripts and run the new client tests.
- Added documentation describing the publication path, the empty initial state, the 20-session retention policy, and the GitHub Pages settings requirement.

### Evidence and limitations
- The new catalogue is deliberately empty until the next successful controlled benchmark workflow completes the publisher step. No live recorded-results display has yet been populated in production.
- The workflow requires repository Actions settings to allow GITHUB_TOKEN contents write. This cannot be changed or verified through repository file commits.
- GitHub Pages must be enabled in repository Settings → Pages → GitHub Actions by an administrator. No deployment is claimed.
- The dashboard fetches the committed static catalogue; raw measurements remain in the 90-day Actions artifact linked from the run page.
- The publisher and dashboard client tests are added to CI. Their pass/fail status must be checked after the queued workflows complete.
- No new database benchmark measurements were generated by this development change.


### Follow-up verification and deployment configuration — 2026-12-24
- Re-opened the published ScienceDirect article and checked the methodology/results text. Confirmed the paper's four-engine scope, five dataset sizes (1M–5M in 1M increments), eight operations, three cold-start runs without warm-up, isolated 2-core/8-GB/60-GB VMs, and query-level time/memory framing. Expanded BENCHMARK_SPEC.md with a direct comparison against this lab's 1M-only, two-engine, one-warm-up, shared-runner and batch-memory deviations.
- Re-read wpgaurav/design-slop SKILL.md and its before/after examples, including the card-soup and fake-dashboard-proof examples; re-read agshinrajabov/no-slop-design SKILL.md and samber frontend-design-deslop SKILL.md. Applied the relevant rule by adding a flat, source-linked table and honest empty/error states rather than decorative result cards or unsupported winner claims.
- Added a minimal GitHub Pages workflow that packages only index.html, the two dashboard client scripts and the static result catalogue. The benchmark publisher checks whether the repository Pages endpoint is available and dispatches deployment only when Pages is enabled. The owner still must configure Settings → Pages → GitHub Actions.
- Browser CI for commit 5b078bc2f1b1622b50ed7a2981fda67d80805c80 passed: six Chromium tests, including populated and empty recorded-results states, the mocked API flow, simulation CSV export and 375 px overflow.
- Runner/API/live-client CI passed: 45 Python tests were discovered (browser-only tests are skipped in this non-browser job), 9 Node tests passed, and the separate API workflow passed 11 tests.
- The controlled paired-engine workflow triggered by the integration workflow change is still queued/pending at the time of this entry. No additional empirical run or successful catalogue publication is claimed yet.
- The catalogue remains empty until a successful workflow on main publishes a validated summary. Pages is not confirmed enabled, and no deployment is claimed.


### Publisher rebase correction and Pages setup check — 2026-12-24
- Review of the first queued publisher run found a sequencing defect: the generated catalogue was written before checking out the latest main branch, so checkout could overwrite the new catalogue. Fixed the workflow to preserve the generated JSON in RUNNER_TEMP, update to origin/main, then restore and commit the generated file.
- The first Pages deployment attempt (workflow run 51597888447) failed at configure-pages with HTTP 404 because the repository has no Pages site enabled. This is confirmed by the job log, not inferred. The benchmark workflow now checks the Pages endpoint and skips dispatch when the site is absent or not readable.
- The Pages workflow now uses current Node 24 action majors: checkout v5, configure-pages v6, upload-pages-artifact v5 and deploy-pages v5. Automatic enablement is not possible with the default GITHUB_TOKEN: the configure-pages action documents that it requires a PAT or GitHub App token with elevated repository permissions. No such token is configured, and none was created or requested.
- The controlled workflow run 51597534115 is still executing its real 1M PostgreSQL/MySQL comparison; the next queued run 51598087217 includes the catalogue-preservation fix. No new run is described as complete until its result summary and publisher step are verified.


### First successful recorded-results publication — workflow run 8
- Controlled PostgreSQL/MySQL workflow run [51597534115](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51597534115) completed successfully. All steps passed: 1M data preparation and six SQL operations × three measured repetitions on both engines; paired summary validation; artifact upload; and static catalogue publication.
- The new record was committed automatically as b3720c3b5106cb9578a70db7397d1cf59f718a05. The catalogue now contains one published run (run 8). The two earlier successful sessions remain in their own Actions artifacts and have not yet been backfilled into the static catalogue.
- Run 8 used PostgreSQL 17.12 / psycopg 3.3.11 and MySQL 8.4.13 / mysql-connector 9.7.0. PostgreSQL ran first, then MySQL. The hosted containers each had a 2-vCPU / 8-GiB cap. One untimed warm-up and three measured repetitions were used for each of SELECT, JOIN, COUNT, SUM, INSERT and UPDATE.
- Run 8 mean client-observed times (PostgreSQL / MySQL): SELECT 995.739 / 2,306.723 ms; JOIN 1,166.053 / 2,197.807 ms; COUNT 32.359 / 76.584 ms; SUM 75.661 / 133.826 ms; INSERT 208.988 / 109.289 ms; UPDATE 32.796 / 37.487 ms. These are descriptive observations from this one paired run, not stable rankings.
- Peak database-container memory sampled once per second across each entire engine batch was 150.5 MiB PostgreSQL and 574.0 MiB MySQL (derived from recorded bytes). This includes data preparation, warm-up and all measured workloads; it is not query-level memory.
- Artifact [17773311350](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51597534115/artifacts/17773311350) contains raw CSV, metadata, resource summaries and paired summary; retention ends 2027-03-24.
- The recorded-results UI now has real published data in the repository catalogue. Its latest-run view is distinct from illustrative and live API modes. The raw files remain downloadable from the linked Actions run.
- A browser-test assumption was corrected after publication: the empty-catalogue test now supplies its own empty fixture rather than assuming the production catalogue will stay empty. An additional browser test loads the repository's actual catalogue.
- The first Pages deployment attempt failed because the repository Pages site is not enabled (configure-pages returned HTTP 404). This is a settings blocker, not a site build error. Future benchmark runs check the Pages endpoint and skip dispatch when unavailable. A Pages workflow exists, but no deployment is claimed.
- The workflow's follow-up catalogue-preservation fix is included in queued run 11; run 8's publisher itself succeeded and committed the data. Run 11 is still in progress; its result is not included in this entry.


### Verification after publishing the first recorded session
- Static-site/browser workflow [51598292601](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51598292601) passed all seven Chromium tests, including the real repository catalogue, a mocked populated catalogue, a deliberately empty catalogue, simulation CSV, mocked API execution, mode switching and mobile overflow.
- Runner/API/live-client workflow [51598292694](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51598292694) completed successfully: 46 Python tests discovered (3 Playwright-only tests skipped in this non-browser job), 9 Node tests passed.
- Separate API workflow [51598292607](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51598292607) passed all 11 API tests.
- The next controlled real-engine run [51598087217](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51598087217) is running its paired PostgreSQL/MySQL benchmark. It has not yet reached validation, artifact upload or catalogue publication; do not treat it as completed evidence.


## 2026-12-24 — Race-safe empirical catalogue publication

### Inspection and failure diagnosis
- Rechecked the actual default-branch head, current catalogue, publisher, benchmark workflow and publisher tests before editing.
- Inspected failed controlled benchmark run [51598087217](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51598087217). The paired-engine run reached cleanup, but publication failed with Git's exact error: local changes to `data/recorded-results.json` would be overwritten by checkout. This happened because the workflow modified the catalogue from its checkout snapshot before fetching and switching to the newer main branch.
- Confirmed the failure was in the publication/checkout sequence, not evidence of a database benchmark failure. The run's artifact exists, but the workflow's summary validation/publication did not complete; it is not included in the empirical catalogue.

### Changes
- Made `scripts/publish_ci_summary.py` idempotent for an exact replay of an already published workflow run. A duplicate run ID with different empirical payload is still rejected.
- Added `scripts/publish_ci_summary.sh`: fetch and hard-reset to the latest `origin/main` before merging the validated summary, then retry the complete refresh-and-publish sequence up to three times if a push race occurs.
- Replaced the fragile inline Git checkout/copy logic in `.github/workflows/benchmark-integration.yml` with the publication script.
- Added tests for exact idempotent replay, conflicting duplicate rejection and the required fetch/reset/publish/push order.
- Updated README publication documentation.

### Verification boundary
- Code and tests are committed, but no new workflow run has yet executed this fix. The script's GitHub Actions behavior is therefore pending CI verification.
- The previous failed run remains a failed run and is not silently relabelled as successful. Its artifact is retained by Actions, but no validated paired summary was published.
- No new database benchmark or Pages deployment was performed in this batch.


### CI evidence after the publication fix
- Commit `b479b22` triggered runner/API/live-client and API workflows. The combined Python job completed successfully with 48 tests, including the new publisher idempotence and orchestration-order tests; 9 Node tests passed. The separate API job passed 11 tests.
- Static Chromium workflows [51607385414](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51607385414) and [51607400438](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51607400438) were still in progress when this entry was written; browser-level success for this change is not claimed.
- Controlled real-engine workflow [51607385455](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51607385455), run #12, was still executing the paired engine job. Its benchmark and publication outcome is pending and must not be counted as a new completed session yet.
- The publisher script has not yet been exercised to a successful push by the new real-engine workflow. The unit tests verify ordering and idempotency, but only the workflow can validate the full Git fetch/reset/commit/push path.


## 2026-12-24 — Independent-session evidence in the dashboard

### Repository and run inspection
- Inspected the current main head (568bc585) and confirmed the previous publication repair had completed in a real workflow: run #12 (51607385455) finished its PostgreSQL/MySQL benchmark, validation, artifact upload and catalogue publication steps successfully.
- Confirmed the catalogue currently contains two published 1M sessions: run #8 (51597534115) and run #12 (51607385455). Older run numbers mentioned in earlier progress notes are not present in the current catalogue and are not included in this dashboard comparison.

### Completed
- Added a cross-session comparison below the latest-run table. It aggregates each workflow's per-workload mean as one independent session observation, then displays the mean of session means and between-session sample standard deviation for each engine/workload.
- Added paired direction counts across sessions and kept batch-memory peaks listed per run, not averaged or misrepresented as per-query memory.
- The dashboard forms a cohort only from sessions matching the latest run's row count, schema and timing boundary. It shows an insufficiency message when fewer than two compatible sessions exist.
- Added Node unit tests for two-session aggregation and incompatible-scale rejection, plus a Chromium test against the repository's real two-session catalogue.
- Corrected README and benchmark specification to state the actual catalogue count and the statistical unit.

### Research and design review
- Rechecked the 2025 paper record (DOI 10.1016/j.procs.2025.08.268) and current GitHub Pages / Actions documentation. The work remains a focused partial replication, not a full validation.
- Reconsulted wpgaurav/design-slop's SKILL.md and symptom catalogue/before-after guidance, agshinrajabov/no-slop-design, and samber/cc-skills frontend-design-deslop. The additions use one flat table and an explicit small-sample caveat; no new cards, decorative charts or competing actions were added.
- DBMSBenchmarker documentation's emphasis on preserving result-level evidence and distinguishing transfer timing informed the explicit session-mean and timing-boundary labels.

### Verification boundary
- Run #12's actual database, validation, artifact and catalogue publication steps are confirmed successful.
- The new code and browser checks are committed; CI for the new dashboard aggregation change has not yet been checked in this entry.
- No 3M/5M experiment, per-query memory measurement, public API deployment or GitHub Pages deployment is claimed.

### Follow-up hardening and observed summary
- Tightened the session cohort: in addition to row count, schema and timing boundary, it now requires matching measured repetition count, warm-up count and exact PostgreSQL/MySQL versions. This prevents combining runs across a database upgrade or changed repetition policy.
- The two published sessions currently show PostgreSQL lower means in both sessions for SELECT, JOIN, COUNT, SUM and UPDATE; MySQL lower means in both sessions for INSERT. This is a description of two runs only, not evidence of a universal winner.
- The computed mean-of-session-means (between-session sample SD) in milliseconds is: SELECT PostgreSQL 945.295 (71.339), MySQL 2320.289 (19.185); JOIN 1101.332 (91.529), 2213.468 (22.149); COUNT 36.376 (5.680), 77.787 (1.701); SUM 78.398 (3.871), 137.426 (5.091); INSERT 202.423 (9.284), 103.959 (7.538); UPDATE 32.370 (0.602), 36.696 (1.119).
- Latest Node test job passed all 12 tests; Python runner/API job and standalone API job passed. Chromium browser verification for the current commit was still running when this note was prepared.


## Independent-session CSV export milestone — 24 December 2026

### Repository inspection
- Inspected latest main commit `dc0962e2e9b11e104bf255cdbc0c0a4af80ebfb2`, the current recorded-results catalogue, session cohort logic, browser suite, workflows and project documentation.
- Confirmed the catalogue contains two compatible 1M paired PostgreSQL/MySQL workflow sessions. The independent-session view was present but had no export action.

### Implementation
- Added a restrained text-style **Export session summary CSV** action beside the independent-session heading. It is hidden and disabled unless at least two compatible sessions are present.
- The export contains one descriptive row per engine/workload with independent-session count, mean of session means, median, between-session sample SD, minimum/maximum, lower-mean direction count, run IDs and session mean values.
- Batch-memory observations are emitted as separate rows per engine and workflow run. Their scope and sample counts are retained; they are not presented as per-query memory.
- CSV cells are escaped for commas, quotes and line breaks. The browser creates the download locally; no new server or API is required.
- Added Node tests for the summary export, separate memory records, insufficient cohorts and CSV escaping. Added a Chromium test that downloads the real catalogue's session CSV and checks its content.
- Updated README with the export's statistical meaning and the distinction between derived summary and raw Actions artifacts.

### Research and design review
- Rechecked the paper's ScienceDirect record: the 2025 article describes four RDBMS products and 1M–5M records with execution time and memory metrics. This project remains a two-engine focused partial replication with a simplified schema and different measurement conditions. <https://www.sciencedirect.com/science/article/pii/S1877050925026134>
- Rechecked current GitHub Actions artifact documentation: public repository artifacts can be listed/downloaded without authentication, and artifact download links are short-lived redirects. This does not make the full raw artifacts a sensible browser-side static catalogue source; the committed compact summary remains the dashboard data source. https://docs.github.com/en/rest/actions/artifacts
- Rechecked DBMSBenchmarker documentation on separate execution/data-transfer timers, warm-ups, repeated runs and result-set comparison. The export preserves the existing client-observed timing boundary rather than implying server-only execution time. https://dbmsbenchmarker.readthedocs.io/en/latest/Options.html
- Reconsulted wpgaurav/design-slop `SKILL.md`, symptom catalogue and before/after examples; agshinrajabov/no-slop-design; and samber/cc-skills frontend-design-deslop. The export is a single quiet text action, not a new card or chart. Existing typography, palette and spacing were retained. <https://github.com/wpgaurav/design-slop> <https://github.com/agshinrajabov/no-slop-design> <https://github.com/samber/cc-skills/tree/main/skills/frontend-design-deslop>

### Verification boundary
- Code and browser tests were committed and will run through the repository's existing Actions workflows. No local browser or Python execution was available through the GitHub contents interface in this run.
- No new database benchmark was triggered or claimed. The published empirical evidence remains the two previously recorded 1M paired sessions.
- GitHub Pages remains unverified/disabled at repository level; no public dashboard deployment is claimed. The experimental API is still not deployed.
- 3M/5M, SQL Server/Oracle live execution and per-query memory measurement remain unverified or unsupported.


### Verification follow-up — independent-session CSV and Pages guard

- The first Node run exposed a fixture omission: the sample batch-memory records lacked their documented scope string. The test fixture was corrected; the production exporter preserves the scope when present.
- The first Chromium run exposed that the export binder had not been invoked from `renderSessionComparison`. The binder call was added. The subsequent browser run passed and confirmed a real CSV download from the two-session repository catalogue.
- Node live-client and recorded-results suite: **15/15 passed** in workflow [51627295736](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627295736).
- Python runner/API suite: **50 tests ran** and the workflow passed in [51627295736](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627295736). The separate API suite passed in [51627295684](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627295684), with 11 tests run.
- Chromium browser suite: **9/9 passed**, including `test_independent_session_summary_exports_descriptive_csv`, in [51627295807](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627295807).
- The latest static-site/browser workflow after the Pages guard update also completed successfully: [51627389831](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627389831).
- The Pages workflow now checks the repository Pages endpoint before configuring or deploying. On [run 51627390065](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51627390065), the check succeeded, detected that Pages is not enabled, skipped checkout/build/upload/deploy, and the workflow completed successfully. This is a successful skip, **not a deployment**.
- No benchmark workflow was triggered. Existing empirical catalogue remains two compatible 1M sessions. No new benchmark measurements are claimed.


## 2026-12-24 — Multi-session aggregation compatibility hardening

### Inspection
- Rechecked main at a598219060cddc302a33c6266898927c34cab911, the current empirical catalogue, browser cohort logic, Python multi-session CLI, tests, latest workflow runs and benchmark specification.
- Found a consistency gap: the browser cohort already required equal repetitions, warm-ups and exact engine versions, but the Python multi-session CLI only checked scale, schema and timing boundary. It could pool summaries that the dashboard correctly excluded.
- Found validation gaps in the CLI: non-finite means, incomplete repetition arrays, means inconsistent with repetition values, and missing batch-memory provenance could pass its initial checks.

### Changes
- Aligned the Python CLI compatibility boundary with the browser: same scale, schema, timing boundary, repetition count, warm-up count and exact MySQL/PostgreSQL versions.
- Added validation for exactly the declared finite positive repetition values and a mean consistent with those values at three-decimal published precision.
- Added validation for exact engine versions and whole-engine-batch memory provenance, positive peak bytes and at least two samples.
- Expanded unit tests for mismatched repetitions, warm-ups, engine versions, non-finite means, incomplete repetition arrays, inconsistent means and missing memory scope.
- Updated BENCHMARK_SPEC.md with the shared eligibility and validation contract.
- No dashboard styling or interaction was changed: the existing comparison already applied the stricter cohort boundary. This avoids adding surface area when the defect was in the CLI data contract.

### Verification boundary
- Code, tests and documentation were committed together. CI is triggered by the push; test results will be recorded after the relevant Actions workflows complete.
- No new benchmark was run and no new measurements were added to the catalogue.
- No Pages or API deployment was performed. 3M/5M, SQL Server/Oracle live execution and per-query memory remain unverified or unsupported.


### First CI run findings and correction
- The first CI run found two test-fixture expectation problems, not a production validation defect: the mean-of-session-means fixture expected 22 instead of 24, and the repetition-policy test was rejected earlier by the intended per-session repetition-length validator.
- Corrected the expected aggregate to 24 and made the mismatched-policy fixture internally valid for its declared five repetitions, so the test now reaches and verifies the cross-session compatibility rejection.
- The first run's exact failure log is available in workflow run 51636992391. A follow-up CI run is triggered by this correction; no test pass is claimed until it completes.


## 2026-12-25 — Browser-side empirical evidence validation

### Completed
- Re-inspected the main branch, current catalogue, Python session aggregator, browser catalogue renderer, tests and recent Actions runs before making changes.
- Found that the browser cohort accepted positive workload means without verifying the underlying repetition arrays or their agreement with the stored means. Python's independent-session CLI already enforced those checks, so the two analysis paths could disagree about evidence quality.
- Added a shared browser trust boundary for catalogue sessions: non-empty workflow/source provenance, positive integer scale, valid method metadata, exact engine versions, six expected workload keys, exactly the declared number of finite positive repetition values, means matching the rounded repetition average, and batch-memory observations with engine/scale identity, sampling metadata, source, scope and peak below the declared container limit.
- Duplicate workflow IDs now invalidate a cohort. An invalid latest catalogue record raises an explicit catalogue validation error instead of rendering its means.
- Updated Node fixtures to use complete empirical metadata and added regression coverage for repetition mismatch, mean mismatch, memory above the declared limit, duplicate IDs and malformed latest records.
- Documented the browser-side evidence checks in README.

### Current verification boundary
- Implementation commits: `673acba2c21cee5bda74c9084438dc912bbfe026` and `4185ea1ecac341eb182bbc151db1cf2d9c012491`.
- Regression-test commit: `1a49b162df499845928a4932c30065275ad05f2a`.
- README follow-up: `d274a38fa9c27bcfecda85375ee5651af3ab3beb`.
- CI was triggered by the test commit; check its workflow results before claiming verification.
- No benchmark was run and no empirical catalogue values were changed in this batch.
- Public Pages remains disabled; no deployment is claimed.

### Design/research review
- Re-read wpgaurav/design-slop `SKILL.md`, symptom catalogue and before/after examples; retained the existing interface and fixed a data-trust defect rather than adding visual decoration.
- Re-read agshinrajabov/no-slop-design and samber/cc-skills frontend-design-deslop guidance. The existing project-specific `DESIGN.md` remains the authority; no new UI styling was introduced.
- Current GitHub documentation confirms standard public-repository Linux runners are 4 vCPU, 16 GB RAM and 14 GB SSD, with standard runner usage free for public repositories. This does not establish 3M/5M feasibility; the controlled experiment remains limited to the demonstrated 1M scale.


## 2026-12-25 — Browser empirical-record fixture correction

- Inspected failed Chromium workflow 51646737520 and retrieved its job log. Eight browser tests passed; the recorded-results fixture test timed out because its hand-written catalogue omitted required empirical provenance, repetition arrays, method metadata and memory fields. The production validator correctly rejected it.
- Replaced the abbreviated fixture with the repository's actual validated catalogue JSON. The browser test now exercises the real catalogue schema and asserts the latest-run status, six operation rows, memory disclosure and Actions provenance link.
- This is a test-fixture correction, not a relaxation of production validation. The previous failure is retained as evidence of the stricter validation working as intended.
- Commit: 146a8f5237e51e9204b79f422575d95e864ac959. Browser CI for this commit has not yet been confirmed.


## 2026-12-25 — Backfilled third validated 1M paired session

- Retrieved the still-unexpired Actions artifacts for workflow runs 6, 8 and 12. Each archive contained both engine CSVs, engine metadata, resource summaries, and a paired-summary JSON/CSV.
- Independently checked all three paired summaries against the current Python multi-session contract: empirical summary type, numeric workflow ID, source revision, exactly MySQL/PostgreSQL, three positive repetition timings for each of six operations, means matching the repetitions, exact engine versions, and valid whole-engine-batch memory observations.
- Confirmed the three sessions match on 1M scale, simplified schema, client-observed timing boundary, three measured repetitions, one warm-up, MySQL 8.4.13 and PostgreSQL 17.12. No dataset or version mismatch was found.
- Backfilled workflow run #6 into `data/recorded-results.json`; the catalogue now contains runs #12, #8 and #6 in descending workflow order. The complete raw evidence remains in each original Actions artifact; no raw CSV was reconstructed or altered.
- Recomputed descriptive cross-session statistics from the three session means. This remains a small descriptive cohort, not a significance test or universal ranking.
- Updated the browser regression test and README to expect three independent sessions. The browser fixture now uses the repository's real validated catalogue rather than an abbreviated object that correctly failed production provenance checks.
- The corrected browser fixture workflow 51655687139 passed all nine Chromium tests. The data-backfill commit's browser run 51655845741 and the three-session regression run 51655894189 were still running at the time of this entry.
- Backfill commit: 4e9d06c05c76b838f7869326fef2adf7a200331c. Three-session test commit: 4566f5ac7fa6bbeaac2616a702aa88db34e27052. README update: 1eef5226ee0f6e92d73d066c6616577562c1ab2b.


## 2026-12-25 — Host disk-headroom evidence for scale planning

### Completed
- Re-inspected the latest default-branch commits, benchmark wrapper, multi-session validation, workflow, and current experiment specification before changing the runner.
- Extended `scripts/run_ci_benchmark.py` to sample free space on the runner root filesystem at the existing resource-sampling interval, before, during, and after each engine batch.
- Added an explicit `host_disk_observation` metadata object containing total capacity at start, free bytes at start, minimum free bytes observed, free bytes at end, interval, sample count, metric and scope.
- Kept this separate from Docker container memory and explicitly state that host root filesystem headroom is not attributable to a particular database container or writable layer.
- Added a unit test for the disk-capacity snapshot helper and documented how the observation should and should not be used.

### Why this is the next safe milestone
- The current controlled Actions path is restricted to 1M rows. The runner's published 14 GB SSD capacity is not proof that larger database volumes fit.
- Capturing host free-space headroom during each real engine batch provides evidence for a later capacity decision without prematurely enabling 3M or 5M.
- This does not measure exact per-database disk consumption. A future scale trial still needs database-specific volume accounting and an explicit safety margin.

### Verification boundary
- Script commit: 4772aa9fef678f9ba8082b7d30f02a680d5ecd34.
- Unit-test commit: aa39240af192c2cf35cc15ebf5e35e4daa05d55a.
- Documentation commit: 0261c38c05fb3a786b57e35705c4e231a9becc1e.
- The Actions workflows triggered by these pushes must be inspected before claiming CI success. No new benchmark measurements are claimed in this progress entry.
- No Pages/API deployment was performed.

### Current external references checked
- GitHub's current public-runner documentation lists ubuntu-latest as 4 vCPU, 16 GB RAM and 14 GB SSD; standard runner usage is free and unlimited for public repositories. This does not guarantee usable disk space after image and service overhead.
- DBMSBenchmarker documentation supports keeping runs, warm-ups, timers and result-set comparison explicit rather than collapsing unlike timing boundaries.
- Revisited wpgaurav/design-slop SKILL.md, symptom catalogue and before/after examples; agshinrajabov/no-slop-design SKILL.md; and samber/cc-skills frontend-design-deslop SKILL.md. No UI changes were warranted for a measurement-provenance improvement.


## 2026-12-25 — Propagate and recover host disk-headroom evidence

### Completed in this batch
- Inspected the latest main commits (ending at `af697ee`), runner, paired summarizer, publisher, catalogue renderer, tests and existing Actions artifacts before changing the pipeline.
- Downloaded the original unexpired artifacts for workflow runs 51663594755 (#13) and 51663603800 (#14). Inspected both metadata files per engine; host disk observations were present in the raw artifacts but were dropped by the paired summary and publisher.
- Extended the CI resource JSON to carry the same `host_disk_observation` object as the engine metadata.
- Added paired-summary validation for root filesystem metric/scope, integer byte values, filesystem bounds, minimum-free consistency and sampling metadata; the resource copy must match metadata exactly.
- Added the disk observation to each engine paired summary and required it at publication time.
- Extended the independent-session aggregator to validate and preserve optional historical disk observations without rejecting legacy sessions that predate the instrumentation.
- Extended browser validation, resource-history copy and independent-session CSV with separate host-disk rows. Historical runs without a disk sample remain valid and display as not recorded.
- Backfilled original disk observations for runs #13 and #14 from their downloaded engine metadata. No values were inferred from timing summaries.
- Renamed the dashboard resource-history label so host disk is not incorrectly presented as memory.

### Recovered measurements
- Runner root filesystem total reported by `shutil.disk_usage("/")`: 154,993,672,192 bytes (about 144.3 GiB) in both workflow artifacts.
- Run #13 minimum free bytes: MySQL 89,855,377,408; PostgreSQL 89,455,763,456.
- Run #14 minimum free bytes: PostgreSQL 89,601,933,312; MySQL 89,442,017,280.
- These are host-wide root-filesystem observations, not database-specific volume consumption. The official GitHub public-runner documentation currently lists 14 GB SSD, which differs from the filesystem total observed inside these runner jobs. Both facts are documented; no scale increase is inferred from the discrepancy.

### Verification boundary
- Added Python tests for disk observation preservation, mismatched resource metadata and impossible minimum-free values.
- Added publisher rejection coverage for invalid disk observations.
- Added independent-session and browser tests for optional disk provenance and CSV export.
- These tests are committed for GitHub Actions execution; no test pass is claimed until the resulting workflows complete.
- No new database benchmark was triggered in this batch. The two recovered runs are existing real experiments.
- No public deployment was performed.

## 2026-12-25 — Verification follow-up for host-disk provenance

- Pull request #1 was merged to main as `2d9075aa72c91e4e0feb5bf9b3340bd9784703a7`.
- On the merged code, runner/API/live-client workflow 51681757080 passed: Python unittest discovery ran 63 tests; Node live-client and recorded-results tests passed 21/21.
- Separate API workflow 51681757115 passed: 11 tests and OpenAPI generation.
- Static/browser workflow 51681757096 passed: Chromium browser suite ran 9 tests, including the five-session resource history and CSV export.
- Pages workflow 51681757159 completed successfully only because the Pages-disabled guard skipped checkout, configure, assembly, upload and deployment. No public site was deployed.
- Real benchmark workflow run 51681757160 was still executing the paired 1M PostgreSQL/MySQL batch at the latest inspection. Its new disk propagation and catalogue publication have not yet been confirmed by a completed run.
- The test suite and browser test verify the disk metadata contract and the recovered run #13/#14 catalogue entries; the in-flight run is the next end-to-end confirmation.

## 2026-12-25 — Separate resource export from independent-session CLI

- Re-inspected main and verified real benchmark run #15 (51681757160) completed both database executions, paired validation, artifact upload and catalogue publication.
- Downloaded artifact 17806353418 and inspected its paired summary and engine resource records. Both engines contain host root-filesystem observations, and the current catalogue includes them.
- Added a companion `multi-session-resources.csv` to the Python independent-session CLI. Each row identifies workflow, engine, resource metric, byte value, sample count, interval where applicable, and scope.
- Kept workload timing CSV unchanged and separated resource rows so batch memory and shared host disk headroom cannot be mistaken for query-level metrics.
- Added tests for row counts, metric separation, workflow provenance and legacy sessions without disk instrumentation.
- Changes are on a feature branch pending CI; no test pass is claimed until workflows finish. No new benchmark or deployment was performed.


## 2026-12-25 — Independent-session resource export and CI correction

- Re-inspected the current main branch, open PR #2, its complete diff, latest empirical catalogue, existing DESIGN.md, and all PR workflow results before continuing.
- Verified that PR #2's Python workflow completed 66 tests successfully (9 browser-only skips); the three resource-export regression tests passed. Its API workflow passed 11 tests and OpenAPI generation.
- Inspected the failed Chromium log. The only failure was a stale assertion expecting five independent sessions after run #15 had already brought the validated catalogue to six. Updated the browser assertion to derive the expected cohort count from the repository catalogue rather than hard-coding a historical count.
- Added a CLI-level integration test that invokes the actual summarizer entry point and checks that JSON, workload CSV and resource CSV are all written, including the expected resource-row count.
- Updated README cohort provenance to include workflow run #15. The resource CSV remains separate from the workload timing CSV; batch memory and shared host disk headroom remain distinct record types.
- The corrected branch head is `c8520540c1872a9f614033a75b688b6185f4c517` at the time of this entry; CI for the latest branch updates is running. Do not merge or claim the browser suite passed until the new run completes.
- No new benchmark was executed, no empirical values were modified, and no deployment was performed.


## 2026-12-25 — Merge and synchronize independent-session resource export

- PR #2 (independent-session resource CSV) was merged after all three required workflows completed successfully on head commit 7b671b64b318167e5a8621d78f62e44c11a7b89f.
- Chromium dashboard workflow 51696723628 completed successfully, including the real-browser test step. Runner/API/live-client workflow 51696723611 completed successfully; the CLI integration test generated JSON, workload CSV and resource CSV. Separate API workflow 51696723585 completed successfully.
- Squash merge commit: 7e28b046011cc151df984f3470bca152f3111ba0.
- Reconciled two stale statements in BENCHMARK_SPEC.md that still described a two- or five-session cohort. The current catalogue contains six validated 1M sessions: workflow runs 6, 8, 12, 13, 14 and 15. No measurements were added or changed by this documentation correction.
- Rechecked current GitHub public-runner documentation: standard public Linux runners are 4 vCPU, 16 GB RAM and 14 GB SSD, with standard usage free and unlimited for public repositories. Larger 4-vCPU Ubuntu runners with 16 GB RAM and 150 GB SSD are documented as larger-runner configurations; they are not assumed available under the current no-cost setup.
- Rechecked DBMSBenchmarker documentation: it separates connection, execution and transfer timing; supports warm-up and repeated runs; and offers mean, median, spread and result-set comparison. This reinforces explicit timing boundaries and descriptive session-level aggregation.
- Re-read wpgaurav/design-slop SKILL.md, symptom catalogue and before/after examples; agshinrajabov/no-slop-design SKILL.md; and samber/cc-skills frontend-design-deslop SKILL.md. The current dashboard design was left unchanged because this milestone addresses evidence consistency, not presentation styling.
- No benchmark was triggered. No new empirical measurements are claimed. 3M/5M remain disabled pending database-specific volume accounting and a controlled capacity trial. GitHub Pages and the API remain undeployed.


## 2026-12-25 — Database-specific storage footprint instrumentation

### Implemented on feature branch
- Inspected the latest main commits, current benchmark runner, service-container workflow, paired summarizer, publisher, tests and current benchmark specification before implementation.
- Added Docker inspection of each engine's exact data mount: PostgreSQL `/var/lib/postgresql/data` and MySQL `/var/lib/mysql`. The wrapper resolves the mount source from container metadata and measures that source with host-side `sudo du -sb` (required because Docker volume directories may be root-owned); it also records Docker's container writable-layer size.
- Captures only two snapshots per engine: immediately before destructive preparation and immediately after all workloads. Records start/end bytes and deltas for the database volume and writable layer. This avoids repeated recursive disk scans during timed workloads.
- Fails closed if the expected database data mount cannot be identified or measured; shared root-filesystem free space is never substituted for database storage.
- Propagates the storage observation through resource JSON, paired-summary validation and the published catalogue. The publisher rejects missing or inconsistent database-specific storage metadata.
- Added unit tests for exact mount resolution, missing-mount rejection, boundary growth calculation, paired resource consistency and publisher rejection.
- Updated runner/specification documentation and README to define this as scale-feasibility evidence only, not a query-performance metric or peak disk measurement.

### Verification boundary
- Branch: `feature/database-volume-accounting`.
- Latest branch head at PR creation: `aedac2c2f8e14c4c993d02dcc003fb081643e533`.
- Corrected-head PR workflow run 51711373377 passed the Python suite (74 tests, 9 browser-only skips), runner CLI check, API import/OpenAPI check, and Node live-client job. Separate API run 51711373416 passed 11/11 tests. The Chromium workflow 51711373351 completed successfully: static dashboard validation passed and the real Chromium browser suite passed 9/9, including catalogue rendering, independent-session CSV export and the 375 px overflow check.
- No database benchmark was triggered and no empirical catalogue values were changed. Existing historical sessions do not contain database-volume measurements and are not backfilled.
- No 3M/5M capacity claim is made. Boundary growth from repeated 1M runs and an explicit safety margin are still required before a larger trial.
- No Pages/API deployment was performed.

### Current external checks
- GitHub's current documentation lists standard public Linux runners as 4 vCPU, 16 GB RAM and 14 GB SSD; public-repository standard runner use is free and unlimited. Larger runners are separately documented and are not assumed to be included in the no-cost baseline.
- The 2025 reference paper describes a four-engine, 1M–5M comparison; this implementation remains a two-engine, simplified-schema partial replication.
- DBMSBenchmarker separates connection, execution and result-transfer timers and supports repeated runs and aggregation. Our existing client-fetch boundary remains explicitly documented.
- Re-read wpgaurav/design-slop `SKILL.md`, symptom catalogue and before/after examples; agshinrajabov/no-slop-design `SKILL.md`; and samber/cc-skills frontend-design-deslop `SKILL.md`. The existing `DESIGN.md` already answers audience, hierarchy and product-state needs; no cosmetic UI change was warranted for this instrumentation milestone.


### CI failure inspected and corrected
- First PR validation run: Python test job failed during import of `tests/test_ci_summary.py`; the log identified an unmatched closing brace in the new metadata fixture. The seven new runner-level storage tests had already passed before test discovery reached that syntax error.
- Corrected the fixture's closing braces in commit `27ce3b9964a75a25aab6ff02d23bc884c3be55d4`. The API workflow passed 11/11, and the live-client Node workflow passed. The Python and Chromium jobs from the first attempt were not successful evidence for the final branch head; rerun CI on the corrected head before merge.


## 2026-12-25 — Larger-scale storage feasibility preflight

### Repository evidence inspected
- Latest main commit before this batch: `cfe255f08e872a19b08c4dcb298c63a46a82b97a`, an automatic catalogue publication following benchmark workflow #16.
- Workflow #16 completed successfully: [Actions run 51711508757](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51711508757). Its single job completed container initialization, both real engine batches, paired validation, artifact upload and catalogue publication.
- The catalogue contains seven independent 1M timing sessions. Workflow #16 is the only session currently carrying database data-volume boundary observations for both engines.
- Run #16 recorded PostgreSQL data-volume growth of 412,753,920 bytes and MySQL growth of 176,581,834 bytes. These are start/end `du -sb` differences, not peak storage.
- The same run reported root-filesystem total 154,993,672,192 bytes, while current GitHub public Linux runner documentation lists 14 GB SSD. The capacity basis is unresolved; root free-space readings cannot be used to authorize a larger trial until reconciled.

### Completed in this batch
- Added `scripts/assess_scale_feasibility.py`, a read-only preflight for 3M/5M using the empirical catalogue.
- It requires at least three independent complete storage-observed 1M sessions, validates both engines' data-volume and host-disk metadata, checks engine-version consistency, and flags the runner-capacity discrepancy.
- It calculates a worst-observed-growth linear screening projection with a 30% documented-capacity reserve. The estimate is explicitly not a measured footprint or capacity guarantee.
- The tool can return only `blocked` or `eligible_for_manual_trial_review`; it never launches an experiment or changes the hosted workflow scale.
- Added eleven unit tests for current insufficiency, manual-review eligibility with consistent fixtures, capacity mismatch, incomplete observations, duplicate sessions, missing engine versions, invalid host-disk scope, incompatible method metadata, 3M/5M projection ordering, invalid options and the actual published catalogue's blocked state.
- Added `SCALE_FEASIBILITY.md` and updated runner/README documentation. Corrected the runner guide's stale statement that successful workflow summaries do not publish to the dashboard.

### Verification boundary
- New script and tests are committed to branch `feature/scale-feasibility-preflight`; CI has not yet run on this branch.
- No 3M/5M benchmark was started. The workflow remains 1M-only.
- No dashboard UI changes were needed; the preflight is a research/operations tool and does not add controls or simulated measurements.
- No Pages or API deployment was performed.

### Current research checks
- GitHub's current official runner reference lists standard public Linux runners as 4 vCPU, 16 GB RAM and 14 GB SSD, and says standard runner usage is free and unlimited for public repositories.
- Current DBMSBenchmarker documentation describes timing execution and result transfer, repeated query runs and cross-DBMS comparisons; this supports retaining the existing client-fetch timing boundary and independent-session separation.
- Re-read wpgaurav/design-slop `SKILL.md`, symptom catalogue and before/after examples; agshinrajabov/no-slop-design `SKILL.md`; and samber/cc-skills frontend-design-deslop `SKILL.md`. The existing `DESIGN.md` and static dashboard already meet the current product needs; no visual redesign was warranted.


### CI failure inspected and corrected
- The first Python test run exposed incomplete synthetic fixtures: the new preflight correctly requires host-disk scope, sample count and sampling interval, but the initial test fixture omitted those fields. Six tests consequently treated otherwise complete fixtures as ineligible, and one projection-order test received null projections.
- Added the missing host-disk provenance fields to the fixtures. This is a test-data correction; production validation was intentionally kept strict.
- Re-ran the PR workflows on the corrected branch head. Results must be inspected before merge.

- Tightened the preflight after reviewing the comparison contract: storage-observed sessions must now share the same schema, timing boundary, three-repetition policy and one-warm-up policy before their storage growth can be pooled.


### 2026-12-25 — Scale preflight provenance hardening
- Merged PR #5 after inspecting all three PR-head workflows: runner/API/live-client, API contract, and Chromium/static browser checks all completed with success on commit `d6406b92387e28ac7ecbb998c365aa414c993b94`.
- Started a follow-up branch to close validation gaps found in the preflight code review. The previous validator checked volume arithmetic and broad host-disk scope but did not require the exact database mount path, mount type, source, measurement boundary, or writable-layer arithmetic.
- The hardened validator now requires the expected MySQL/PostgreSQL data directory, a recognized mount type, the documented two-snapshot boundary, source evidence for `du -sb` and Docker `SizeRw`, non-negative integer start/end values, and internally consistent volume and writable-layer deltas.
- It validates paired engine batches use the same root-filesystem total, requires a 40-character source revision, and excludes every occurrence of a duplicated workflow ID rather than allowing catalogue order to choose one.
- Expanded tests cover invalid storage source, writable-layer arithmetic, engine data-directory mismatch, paired host-total mismatch, duplicate-ID poisoning, and invalid boolean minimum-session input.
- Updated `SCALE_FEASIBILITY.md` with the stronger evidence contract and explicit separation of writable-layer growth from database-volume growth.
- The actual catalogue still contains one complete storage-observed paired session (#16); the preflight must remain blocked. No 3M/5M run was started and no empirical records were altered.
- Follow-up branch: `feature/harden-scale-evidence-validation`. CI for this follow-up head has not yet completed at the time of this note.


## 2026-12-25 — Runner filesystem diagnostic artifact

### Implemented
- Re-inspected main at ac607e7bb84ad6568f7780aa56db06efd5cae0a4, the seven-run empirical catalogue, the 1M-only workflow and scale-feasibility documentation.
- Verified the catalogue contains seven 1M timing sessions (workflow runs 6, 8, 12, 13, 14, 15 and 16); workflow #16 is the only published session with database-specific storage boundary observations. Corrected the stale README count and run list.
- Added scripts/inspect_runner_filesystems.py. It records root/workspace filesystem capacity, findmnt identity, df output, lsblk device topology and runner image/OS/architecture identifiers.
- Added the diagnostic to the raw Actions artifact before database execution. It runs outside measured query intervals and is explicitly typed as infrastructure diagnostic, not performance data.
- Added the script to the benchmark workflow push path filter so a merged change will produce a fresh real 1M experiment and diagnostic artifact.
- Updated runner, scale-feasibility and README documentation. No empirical catalogue values were changed.

### Research checks
- GitHub's current public runner reference lists standard Ubuntu Linux runners as 4 vCPU, 16 GB RAM and 14 GB SSD; standard public-repository runner use is free and unlimited.
- Docker's official PostgreSQL image documentation notes the PostgreSQL 18 data-directory layout change; the current benchmark uses PostgreSQL 17 and its /var/lib/postgresql/data mount. The official MySQL image documents /var/lib/mysql as its data directory.
- DBMSBenchmarker documentation distinguishes connection, execution and result-transfer timers; this batch does not change query timing.
- Re-read Design Slop SKILL.md, symptom catalogue and before/after examples; No Slop Design SKILL.md; and frontend-design-deslop SKILL.md. No UI change was warranted for this infrastructure-diagnostics batch.

### Evidence boundary
- No diagnostic has yet been collected from a new real workflow run. The new script and workflow step await PR CI and, after merge, a fresh benchmark run.
- The diagnostic does not prove physical SSD capacity or usable free space. It records mount/device evidence for review.
- The benchmark remains 1M-only. No 3M/5M experiment, new empirical result or deployment is claimed.


### Corrected runner disk-capacity interpretation
- Rechecked GitHub's current runner reference and the runner-images maintainer discussion in issue #14405 dated 16 July 2026.
- Corrected the earlier interpretation: the 14 GB figure is the conservative guaranteed free disk space, not a total-root-filesystem size to compare directly. The maintainer explicitly states 14 GB guaranteed free; the same discussion shows a standard runner with a 72 GB root filesystem and 16 GB free.
- Updated the scale preflight to cap observed minimum free space at the 14 GB guarantee, then apply the 30% reserve. It no longer blocks solely because total root filesystem size exceeds 14 GB.
- Updated the regression test: three complete synthetic sessions with a 155 GB root filesystem and at least 14 GB observed free space can pass the headroom screen. This is test logic, not empirical evidence. The actual catalogue still has only one storage-observed run, so it remains blocked by the three-session requirement.
- Updated SCALE_FEASIBILITY.md and README to distinguish filesystem total from guaranteed free space.


## 2026-12-25 — Run #17, runner-profile comparability and automated scale reports

### Real benchmark evidence
- Merged PR #7 and verified its main-branch benchmark run: [workflow #17](https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/51742578847).
- Both real database containers completed 1M-row preparation and all six SQL operations; paired validation, raw artifact upload and catalogue publication succeeded. The artifact contains raw per-repetition CSVs, engine metadata/resource JSON, paired summary and runner-filesystem-diagnostics.json.
- Run #17 used MySQL 8.4.13 and PostgreSQL 17.12, one untimed warm-up and three measured repetitions. Read timings include complete client fetch; COUNT/SUM include scalar result fetch; INSERT/UPDATE include commit. Batch memory includes preparation, warm-up and all workloads; it is not per-query memory.
- The run's observed data-volume growth was 159,804,618 B for MySQL and 412,643,276 B for PostgreSQL. Writable-layer growth was zero for both.
- Peak whole-batch Docker memory was 600,834,048 B for MySQL and 152,882,380 B for PostgreSQL.
- Run #17 root-filesystem minimum free space was 89,875,812,352 B during MySQL and 89,476,345,856 B during PostgreSQL; root total was 154,993,672,192 B.

### Runner filesystem diagnostic
- The diagnostic step completed and the raw artifact was downloaded and inspected.
- Root and workspace resolve to the same ext4 mount: /dev/sda1, 154,993,672,192 B total. lsblk identifies a 161,061,273,600 B virtual disk (/dev/sda, model "Virtual Disk"). At diagnostic capture, free space was 90,035,752,960 B.
- Runner image: ubuntu26 / 20261214.36.1; kernel/platform: Linux 7.0.0-1024-azure x86_64; four logical CPUs. Raw metadata reports 15,983 MiB host memory after normalization and 2 vCPU / 8 GiB limits per database container.
- The 14 GB documented figure is a guaranteed-free-space floor, not the total root filesystem size. The observed 150 GB virtual disk and ~90 GB free are not contradictory; the preflight conservatively caps usable free space at 14 GB and retains 30%.

### Runner-profile comparability and scale screening
- Inspected both raw artifacts (#16 and #17). Their stable runner profiles match: same OS/kernel, architecture, CPU count, image OS/version, host RAM rounded to MiB, workspace filesystem capacity and database-container limits. The raw host-memory values differ by only 8 KiB and normalize to the same 15,983 MiB profile.
- Backfilled the normalized profile for #16 and #17 from both engine metadata files in their raw artifacts. No mount identity was backfilled for #16; only fields present in its raw metadata were added.
- Updated the paired summarizer and publisher to persist normalized runner profiles for future sessions. The scale preflight now excludes sessions missing a profile and blocks pooling sessions with different profiles.
- Across #16 and #17, worst observed per-1M growth is 412,753,920 B PostgreSQL and 176,581,834 B MySQL. Linear screening projections are 1,178,671,508 B additional for 3M and 2,357,343,016 B for 5M. Conservative headroom after the 30% reserve is 9,800,000,000 B. These are projections, not measurements; only two independent storage sessions exist, so both targets remain blocked.
- PR #8 adds post-publication generation of both preflight JSON reports and includes them in the raw artifact. The report step will first run on the next successful main-branch benchmark after PR #8 merges.

### Verification and deployment
- PR #7 checks passed: 94 Python tests (85 passed; 9 browser-only tests skipped in that job), Node live-client tests 21/21, API tests 11/11, Chromium browser tests 9/9.
- Main-branch run #17 completed the controlled benchmark, validation, upload and catalogue publication successfully.
- GitHub Pages dispatch was skipped because the Pages API was not enabled or readable; no deployment is claimed.
- The PR #8 changes are awaiting CI; no new 3M/5M experiment is enabled or claimed.


## 2026-12-25 — Runner-profile-aware automatic preflight pipeline (PR #8)

### Implemented
- Normalized stable runner metadata from each engine's raw hosted_runner metadata. The profile includes OS/kernel, architecture, logical CPU count, host RAM rounded to MiB, runner image OS/version, workspace filesystem capacity, root filesystem total and per-container CPU/RAM limits. Changing free-space samples are deliberately excluded.
- Paired summarization now rejects MySQL/PostgreSQL runner-profile mismatch. Publication persists the profile into recorded-results.json and validates that root filesystem total agrees with each engine's host-disk observation.
- The scale preflight now excludes sessions without a valid profile, checks profile equality across candidate sessions and reports the number/profile of comparable runner environments.
- Backfilled the stable profile for runs #16 and #17 from both engines' raw metadata artifacts. Both runs match exactly after rounding the 8 KiB host-memory byte difference to the same 15,983 MiB profile. Root filesystem total was taken from each run's host-disk metadata; no mount source/type was backfilled for #16.
- Reordered the controlled workflow so that, after successful catalogue publication, it generates separate 3M and 5M preflight JSON reports. The raw artifact upload now occurs after those reports and includes the runner diagnostic and preflight outputs.
- Added the preflight, summarizer and publisher scripts to the benchmark workflow's push path filter so future evidence-pipeline changes trigger the integrated workflow.

### Current evidence
- Eight paired 1M timing sessions are published; #16 and #17 have complete storage observations and matching runner profiles.
- Worst observed 1M growth across the two sessions is 412,753,920 B PostgreSQL and 176,581,834 B MySQL. Linear additional-volume projections: 1,178,671,508 B for 3M and 2,357,343,016 B for 5M. Conservative free-space basis is 14 GB less a 30% reserve (9.8 GB). These projections do not authorize either scale.
- The three-session evidence requirement remains unmet. 3M and 5M remain blocked until a third independent session with matching engine versions, method and runner profile is published.

### Verification boundary
- PR #8 is awaiting CI. The current main branch still contains the run #17 artifact and the previous successful workflows.
- The automatic preflight report step will be exercised by the next successful main-branch benchmark after merge; no reports from PR #8 have been produced yet.
- No 3M/5M benchmark or public deployment is claimed.


## 2026-12-25 — Guarded manual 3M workflow (implementation pending CI)

### Evidence inspected
- Re-inspected main at a3fea2d518eb6d2bef113beca5ca7d08f43b2b00, the 1M-only workflow, runner, summarizer, scale preflight and published catalogue.
- Inspected successful main workflow #18 and downloaded artifact 17832158944. Its 3M and 5M reports contain three independent storage-observed sessions (#16–#18), matching PostgreSQL 17.12 / MySQL 8.4.13 versions, method and runner profile. Both reports are eligible for manual trial review, not authorization.
- Corrected the stale repository-catalogue test expectation from two to three storage-observed sessions; main catalogue has nine 1M timing sessions, with #16–#18 carrying storage observations.

### Implemented on a feature branch
- Added scripts/guard_scale_trial.py, a fail-closed live free-space check validating the 3M preflight and comparing current root free bytes with remaining-engine linear growth projection plus a 4.2 GB reserve.
- Added ten tests for both-engine projection, second-engine projection, insufficient headroom, blocked/wrong-scale preflight, insufficient sessions and malformed inputs.
- Added workflow_dispatch scale choice (1M/3M) and boolean confirmation. Automatic triggers remain 1M. The 3M path recomputes preflight before execution, checks disk before the first engine and checks again before the second.
- Extended runner and paired summarizer scale validation to 3M. A 3M run is artifact-only and does not enter the 1M empirical catalogue; 5M remains disabled.
- Updated README, benchmark specification and runner guide with the guard and claim boundary.

### Verification boundary
- The new guard module was syntax-compiled locally and its ten unit tests passed. It was also exercised against the actual run #18 3M preflight report: the full paired projection passed at 9 GB free, the MySQL-only remaining-engine projection passed at 4.8 GB, and the combined check correctly blocked at 5 GB.
- GitHub PR CI has not yet run. No 3M experiment was dispatched.
- Run #18 preflight is evidence for manual review only. Linear storage projection is not a measured 3M footprint or guarantee.
- No deployment was performed.


### CI follow-up for guarded 3M branch
- On branch head e67613b87ed7aa9e71d78dea9dc0b2e71731a25d, the API workflow completed successfully (11/11 tests), the runner/API/live-client workflow completed successfully (108 Python tests, 9 browser-only skips; Node live-client job passed), and the static/browser workflow completed successfully (Chromium browser job passed).
- The subsequent changes restrict 3M dispatch to main, persist the two live guard reports in the artifact, and rename the catalogue eligibility test. Those later commits have not yet received a fresh workflow result at the time of this update.
- The workflow change itself has not been exercised by a real 3M run. No 3M execution or deployment is claimed.


## 2026-12-25 — PR #10 merged: guarded manual 3M path
- Merged PR #10 as commit 7e25e8ac217929d74dfc280e544cd01d6ef232a1 after all three PR-head workflows passed on final branch head 12f5b776af625cc1d175b4123d8f960407a6543c.
- Final PR-head evidence: 108 Python tests passed (9 browser-only tests skipped in that job), Node live-client tests 21/21 passed, API tests 11/11 passed, and Chromium browser tests 9/9 passed.
- The merged workflow keeps automatic runs at 1M and exposes a main-only manual 3M dispatch requiring explicit confirmation, fresh preflight eligibility, and two live disk guards. Both guard reports are retained in the raw artifact. The 3M paired summary is not published to the 1M catalogue; 5M remains disabled.
- Main push triggered automatic 1M workflow #25 (run 51758249876) to exercise the merged workflow's default path. It was queued at this update; no result is claimed yet.
- No 3M benchmark was dispatched and no deployment was performed.


## 2026-12-25 — Enforce 3M live guards and preserve queued benchmark runs

### Main-branch inspection and defect found
- Re-inspected latest main commit `a3f57d7674a2e71a22bbcb3aa687486627372da9`, the current benchmark workflow, guard implementation, scale-feasibility report, tests and open PRs.
- Main workflow run #25 (`51758249876`) completed successfully: both real database engines ran at 1M, paired validation passed, catalogue publication passed, preflight reports were generated and the raw artifact was uploaded. Artifact ID `17838047228` was downloaded and inspected.
- The run #25 catalogue contains ten paired timing sessions and four complete independent storage-observed sessions (#16, #17, #18, #25). Its 3M preflight JSON reports four sessions, zero blockers and a linear additional-volume screen of 1,179,009,756 B. This remains review eligibility, not a capacity guarantee.
- Critical defect found: although the workflow and README claimed live guards before each 3M engine, the actual main workflow only ran the evidence preflight and then invoked both engines. It did not call `guard_scale_trial.py` at either destructive-preparation boundary.

### Implemented on PR #11 branch
- Added the combined live free-space guard immediately before the first engine, using the actual alternating engine order and recording `scale-guard-before-first.json`.
- Added the second live guard after the first engine stops and immediately before the second engine, checking only the remaining engine's projected growth and recording `scale-guard-before-second.json`.
- Both reports live under `results/`, which is uploaded as the raw artifact.
- Added workflow regression tests that verify the two guard invocations bracket the engine runner calls, automatic runs remain at 1M, 5M is not an execution choice, and concurrency is queued.
- Changed the Actions concurrency group to `queue: max` with `cancel-in-progress: false`, so new benchmark runs do not replace an already pending run. GitHub documents a maximum of 100 pending runs in this mode.
- Updated README, BENCHMARK_RUNNER.md and SCALE_FEASIBILITY.md. The scale document records run #25 and the fourth storage-observed session.

### CI failure inspected
- PR #11 Python workflow initially failed one existing catalogue test: it asserted exactly three independent storage sessions after run #18. The actual main catalogue now contains four after successful run #25. Updated the test to require at least three qualifying sessions, preserving the intended gate while allowing future evidence additions.
- The first PR #11 CI cycle: Node live-client tests passed; API contract tests passed; static/live dashboard checks passed; Chromium installation was still running. Python suite had one stale-count failure. Corrected test is committed; fresh CI is pending.

### Evidence and claim boundary
- No 3M experiment was dispatched. No larger-scale empirical result is claimed.
- Run #25 is a genuine 1M PostgreSQL/MySQL paired experiment and the current 3M preflight evidence source.
- PR #11 corrects the mismatch between documented and actual workflow behavior. It must pass fresh CI and be merged before any 3M trial is considered.
- The original 3M path remains unverified until a manual main-branch dispatch produces an artifact containing both live guard reports and actual 3M engine results.
- No public deployment was performed.


## 2026-12-25 — Post-merge guard verification and specification reconciliation
- PR #11 was merged as `9fb705e87f1c9859844d2a99d9e93f75f21c4697` after its final Python/Node, API and Chromium workflows all completed successfully.
- The merged workflow now invokes the combined live free-space guard immediately before the first engine's destructive preparation and rechecks the remaining engine after the first completes. Both reports are retained in the uploaded results artifact. Workflow concurrency uses `queue: max` and `cancel-in-progress: false`.
- Post-merge main workflows were triggered: API run 51772138306, browser run 51772138367, runner/API/live-client run 51772138359, and benchmark run 51772138369. These were queued/in progress at inspection; no post-merge pass is claimed here.
- Reconciled stale statements in BENCHMARK_SPEC.md and BENCHMARK_RUNNER.md: current catalogue count is ten 1M sessions; four have database-specific storage observations; hosted Actions batch memory is measured but is not per-query memory; automatic runs stay at 1M, guarded manual 3M is available but not yet empirically executed, and 5M remains disabled.
- No 3M run was dispatched. No public deployment was performed.


## 2026-12-25 — Runner-profile comparison tolerance and run #26 review

### Evidence inspected
- Re-inspected the current main commit, benchmark workflow, open PRs and the actual run #26 artifact (ID 17843985029).
- Run #26 completed both real 1M engines, paired validation, catalogue publication, 3M/5M preflight generation and raw artifact upload.
- The run #26 preflight blocked because five storage-observed sessions produced two exact runner-profile signatures: host_memory_mib was 15,982 in run #26 and 15,983 in the other four. Every other profile field matched.
- The run #26 artifact records MySQL peak batch memory of 601,463,193 bytes and PostgreSQL peak batch memory of 152,253,235 bytes. These are whole-engine-batch container peaks, not per-query memory.

### Implemented on fix/normalize-runner-memory-profile
- Preserve raw host-memory readings but allow a maximum 16 MiB range for runner-profile comparison. This addresses the observed 1 MiB metadata fluctuation without ignoring OS, architecture, runner image, CPU, filesystem or container-limit differences.
- Added regression tests for a 1 MiB reporting delta (accepted) and a difference above 16 MiB (blocked).
- Updated README and SCALE_FEASIBILITY.md with the eleventh timing session, fifth storage-observed session and exact reason run #26 was blocked.
- Kept the explicit 3M confirmation and both live disk guards unchanged. No 3M run was dispatched.

### Verification boundary
- Source and test updates are committed on a feature branch; CI has not yet run for this branch.
- The updated preflight has not yet been executed against the live main catalogue. Its decision must be verified before a 3M dispatch is considered.
- No public deployment was performed.


### Review refinement — keep host-memory tolerance evidence-proportional
- Tightened the runner host-memory profile tolerance from 16 MiB to 1 MiB. The only observed mismatch is exactly 1 MiB; a wider tolerance was not supported by evidence and could mask a real runner change.
- Updated regression coverage so a 1 MiB difference remains comparable while a 2 MiB difference blocks. Raw observations remain preserved.
- This is still a profile-comparability rule, not a claim that host hardware was identical in every respect. The fresh preflight must be regenerated and inspected before any 3M dispatch.


## 2026-12-25 — Run #27 and 3M artifact-integrity follow-up

- Inspected main at `13700ab909e103166b8a370b860f8b7c29467905`, benchmark workflow, scale assessor, live guard, summarizer, tests, documentation and PR state. PR #13 is merged; no PRs were open.
- Main benchmark run #27 completed both real engines at 1M, 18 measurements per engine (six statements × three repetitions), paired validation, publication, 3M/5M preflight generation and raw artifact upload. Artifact 17852940142 was downloaded and inspected.
- Catalogue: 12 paired 1M sessions and six storage-observed sessions (#16, #17, #18, #25, #26, #27). Run #27 PostgreSQL/MySQL data-volume growth: 412,832,932 B / 159,804,618 B; batch-memory peaks: 152,882,380 B / 597,583,462 B; writable-layer growth: zero for both.
- Run #27 3M preflight: six independent sessions, one comparable profile, host-memory range [15982, 15983] MiB within the 1 MiB rule, zero blockers and 1,179,009,756 B linear additional-volume projection. This is review eligibility only; no 3M dispatch occurred.
- Added paired-summary validation requiring a valid 3M preflight and both passing live guard reports in actual engine order. It checks unique workflow IDs, one-profile/1 MiB rule, per-engine projection, first/second guard scope, reserve arithmetic and observed free-space sufficiency. Added twelve focused regression tests.
- Updated README, BENCHMARK_RUNNER.md and SCALE_FEASIBILITY.md with run #27 and the stronger artifact-validation contract. No UI redesign or deployment.
- Current official GitHub documentation lists standard public Linux runners as 4 vCPU, 16 GB RAM and 14 GB SSD; larger runners are separate. DBMSBenchmarker docs distinguish execution and transfer timing and support repeated runs/statistical summaries. The indexed paper describes four engines and 1M–5M; this project remains a two-engine focused partial replication.
- The GitHub connector exposes no workflow-dispatch write action in this run. No 3M benchmark or deployment is claimed.


## 2026-12-25 — Paper source and current design record reconciliation

- Inspected the Library search results for the exact paper title and DOI. The matching 855,669-byte Library PDF is a ten-slide PES research presentation, not the original publisher article. Its slides explicitly retain placeholders for engine versions, dataset sizes, hardware/OS, configuration and published result values. The original DOI URL was inaccessible via the web tool; the indexed record provides bibliographic metadata only. No missing paper method values were invented.
- Created PAPER_SOURCE_NOTES.md to distinguish verified bibliographic facts, what the slide deck states, and unresolved original-paper method details. Updated BENCHMARK_SPEC.md with this source-access limitation and README with a direct source-note link.
- Reconciled DESIGN.md's outdated simulation-only and empty-catalogue statements with the current three evidence paths: deterministic illustrative model, validated recorded empirical Actions catalogue, and optional API-backed live mode. Clarified context-sensitive primary action labels and exact memory scope.
- Current main evidence remains run #27: twelve paired 1M timing sessions, six storage-observed sessions; 3M preflight eligible for manual review only; no 3M execution; 5M disabled.
- Reviewed current GitHub standard public runner documentation, DBMSBenchmarker repeated-measurement/timing practices, and anti-slop references from wpgaurav/design-slop (SKILL.md, symptom catalogue, before/after examples), agshinrajabov/no-slop-design and samber/cc-skills frontend-design-deslop. No visual changes were justified.
- No benchmark or deployment was run as part of this documentation/source-integrity change.


## 2026-12-25 — Main run #28 published after PR #14

- Inspected the post-merge main branch and confirmed the PR #14 result-artifact validator is in the merged revision.
- Main-branch benchmark run #28 completed successfully at 1M. Both real PostgreSQL 17.12 and MySQL 8.4.13 executed all six statements with three measured repetitions; paired validation, catalogue publication, scale preflight generation and artifact upload passed.
- Artifact ID 17854653884 (SHA-256 ce29cbd15e0feb1a85d2009db9523c148df98e0fd38b2997dd91855a02fc3d8f) was downloaded and inspected.
- Catalogue now contains 13 paired 1M timing sessions and seven complete storage-observed sessions (#16, #17, #18, #25, #26, #27, #28).
- Run #28 mean timings (ms), PostgreSQL/MySQL: SELECT 694.934/1825.119; JOIN 806.246/1719.621; COUNT 34.569/60.416; SUM 60.384/112.108; INSERT 335.483/68.487; UPDATE 30.073/41.294. Variation is material for some operations (e.g. PostgreSQL COUNT CV 39.00%, INSERT 44.84%; MySQL UPDATE 35.48%); treat these as descriptive observations.
- Whole-batch peak memory: PostgreSQL 155,608,678 B; MySQL 600,100,044 B. Data-volume growth: 412,737,536 B / 159,804,618 B; writable-layer growth zero for both. Memory spans preparation/warm-up/all workloads, and storage is two-boundary only.
- Run #28 3M preflight: seven independent sessions, one comparable profile, zero blockers, 1,179,009,756 B linear projection. 5M projection: 2,358,019,512 B. No 3M trial dispatched; 5M remains disabled.
- Updated DESIGN.md, README, PAPER_SOURCE_NOTES.md and SCALE_FEASIBILITY.md to reflect run #28 and the current catalogue. Original publisher full text remains unavailable; the matching Library PDF is a presentation deck with placeholders, as documented in PAPER_SOURCE_NOTES.md.
- No deployment was performed.


## 2026-12-25 — Recorded CSV safety and evidence-source reconciliation

- Re-inspected repository main, latest commits, PR state, benchmark workflow, empirical catalogue, run #27/#28 Actions jobs and run #28 artifact metadata. Main was `908b26c3bf4ba950b83ab2a31cecabb4653df8bb`; no PRs were open.
- Confirmed run #27 (workflow ID 51794925356) and run #28 (workflow ID 51802603803) both completed successfully at 1M. Both ran the paired PostgreSQL/MySQL benchmark, published validated summaries, generated 3M/5M preflight reports and uploaded non-expired raw artifacts. Run #28 artifact ID 17854653884.
- Recomputed the current catalogue from `data/recorded-results.json`: 13 paired 1M timing sessions and 7 sessions with both engines' database-storage and host-root-disk observations (#16, #17, #18, #25, #26, #27, #28). The latest published run remains #28; no 3M experiment is present.
- Verified PR #17's merged CSV formula-injection fix and its final main-branch CI: Python runner/API/live-client job 51817169531 passed; API job 51817169517 passed; static dashboard/Chromium job 51817169516 passed. The browser job installed Chromium and exercised the dashboard successfully.
- The Pages workflow 51817169469 completed as a workflow but skipped checkout, artifact assembly and deployment because Pages was not enabled. No public dashboard deployment is claimed.
- Corrected stale run #25 counts in README and BENCHMARK_SPEC. Added one canonical evidence snapshot to README, BENCHMARK_SPEC and SCALE_FEASIBILITY so a regression test can compare documentation to the actual catalogue.
- Replaced earlier detailed paper-method claims in BENCHMARK_SPEC. The publisher full text was inaccessible during this review; the Library PDF is a presentation deck with placeholders. Hardware topology, original schema, dataset scales, query definitions, repetition/cache policy and memory method are now explicitly marked unverified rather than asserted.
- Consulted current GitHub Actions workflow-dispatch docs: manual dispatch requires `workflow_dispatch` on the default branch and repository write access; the REST endpoint requires Actions write permission. The linked GitHub connector exposes GET inspection and repository-content writes but no workflow-dispatch action in this run. No 3M dispatch was attempted.
- Reviewed DBMSBenchmarker documentation on separate client execution/transfer timing and repetition/statistical summaries, plus current anti-slop source files: wpgaurav/design-slop SKILL.md, symptom catalogue and before/after examples; agshinrajabov/no-slop-design SKILL.md; samber/cc-skills frontend-design-deslop SKILL.md and self-audit checklist. No visual changes were justified.
- No benchmark execution, deployment or empirical catalogue mutation was performed in this documentation/test batch.


## 2026-12-26 — Correct runner SSD-capacity interpretation

A fresh review of the current official GitHub-hosted runner documentation found that the standard public Linux runner specification lists **14 GB SSD capacity**. It does not state that 14 GB is guaranteed free at job start. Earlier progress entries describing this as a guaranteed-free-space floor were incorrect and are historical notes, not a valid current assumption.

The scale assessor now uses the lowest observed root-filesystem free-space value from qualifying historical sessions as its screening basis and applies a fixed 4,200,000,000-byte operational reserve. The reserve is an explicit policy value, not 30% of a promised free-space guarantee. The live guard remains mandatory immediately before each destructive engine preparation. The run #28 preflight was produced under the superseded assumption and must not be used to authorize a 3M trial; regenerate it using the corrected assessor. No 3M run was started by this change. 5M remains disabled.

Official source checked 2026-12-26: https://docs.github.com/en/actions/how-tos/write-workflows/choose-where-workflows-run/choose-the-runner-for-a-job


## 2026-12-26 — Publisher full text verified

The ScienceDirect page for DOI 10.1016/j.procs.2025.08.268 exposed the article text during this review. The previous project note that the publisher full text was unavailable is superseded. `PAPER_SOURCE_NOTES.md` and `BENCHMARK_SPEC.md` now record the article's four engine versions, host/VM specifications, eight-table 3NF grocery dataset, table row counts, 1M–5M scale points, eight operations, three repetitions, Python-process restart description and stated client response-time boundary.

The article does not precisely specify the memory API, units or per-query attribution. A Python process restart is not proof that database and OS caches were flushed. The lab remains a focused partial replication: two engines, simplified schema, one JOIN, different SUM/write workload, one warm-up, whole-batch Docker memory and only 1M automatically enabled. Article results are not imported into the lab catalogue.

Source reviewed 2026-12-26: https://www.sciencedirect.com/science/article/pii/S1877050925026134


## 2026-12-26 — Main run #29 and corrected 3M preflight

- Inspected the actual successful main-branch workflow run #29 (ID `51838657126`) and downloaded artifact `17869515865`. The artifact SHA-256 reported by GitHub was `accc08efe5297b5ef7c16f77add114b5a0a5a8ef5323f661eee4c2d09e56921c`; its raw CSV, engine metadata, resource records, paired summary and 3M/5M preflight JSON were inspected.
- Run #29 executed PostgreSQL 17.12 and MySQL 8.4.13 at 1M, with all six statements and three measured repetitions per engine. The paired result was validated and published to the main catalogue.
- The main catalogue now contains 14 paired 1M sessions and eight storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29). Latest run #29 is now the catalogue reference.
- Run #29 batch-memory peaks were 156,657,254 B for PostgreSQL and 600,729,190 B for MySQL. Database-volume growth was 412,832,932 B and 176,581,834 B respectively; writable-layer growth was zero in both. Memory is sampled across the entire engine batch, not per query; storage is measured at two boundaries, not as peak usage.
- The corrected 3M preflight artifact reports eight independent storage-observed sessions, one comparable runner profile, zero blockers, 89,443,606,528 B historical minimum-free-space basis, fixed 4,200,000,000 B reserve and 1,179,009,756 B projected additional combined database volume. Decision: `eligible_for_manual_trial_review`. This does not authorize execution or guarantee capacity; both live guards and explicit dispatch confirmation remain mandatory.
- The 5M preflight projection is 2,358,019,512 B, but 5M remains disabled. No 3M run was dispatched and no 3M result is claimed.
- Updated README, BENCHMARK_SPEC and SCALE_FEASIBILITY to the actual 14/8 catalogue state and the corrected run #29 preflight decision. The evidence regression test now derives its snapshot from the catalogue and checks that the feasibility report does not revert to the superseded preflight status.


## 2026-12-26 — Main run #30 and refreshed scale evidence

- Re-inspected the repository after PR #23 merged. Main was at `2fdc69f4ac2be62d76fe12edde4d8bceef26280b`; no pull requests were open.
- Confirmed controlled benchmark run #30 (workflow ID `51886256022`) completed successfully on the main-branch merge commit. All 29 job steps, including both real database executions, paired-summary validation, catalogue publication, scale preflight generation and artifact upload, completed successfully.
- Downloaded artifact `17887194632` and inspected its 11 files. SHA-256: `9432e0594ce59d19c1721f8c31c4bd962033db00d297f87652956b28e97e4ef6`.
- Verified each engine CSV contains exactly 18 empirical rows: six workload statements (SELECT, JOIN, COUNT, SUM, INSERT, UPDATE), each with repetitions 1, 2 and 3. No TRUNCATE row is present. Both engine metadata files identify PostgreSQL 17.12 and MySQL 8.4.13 respectively, 1M sales_order rows, one untimed warm-up, three measured repetitions and the documented client-observed timing boundary.
- Run #30 session means (ms): PostgreSQL SELECT 998.016, JOIN 1,151.277, COUNT 39.931, SUM 99.161, INSERT 263.011, UPDATE 32.493. MySQL SELECT 2,308.482, JOIN 2,177.045, COUNT 79.627, SUM 133.514, INSERT 84.285, UPDATE 36.468. These are descriptive means from this single paired run, not a general ranking.
- Whole-engine-batch peak memory: PostgreSQL 157,181,542 B; MySQL 597,373,747 B. Database-volume growth: PostgreSQL 412,923,044 B; MySQL 159,804,618 B. Writable-layer growth was zero for both. Memory includes preparation, warm-up and all workloads; it is not per-query memory. Storage is a two-boundary footprint observation, not peak usage.
- The automatic publication created main commit `d522b9a611b1daaa424159da4d8b8732c755375f` and updated the catalogue to 15 paired 1M sessions and nine storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30).
- Run #30 generated refreshed 3M and 5M preflight reports. Both report nine qualifying storage-observed sessions, one comparable runner profile and zero blockers. The 3M projection remains 1,179,009,756 B; the 5M projection remains 2,358,019,512 B. These are linear screening projections, not measured footprints. The 3M decision remains eligible for manual trial review only; no 3M run was dispatched. The 5M execution path remains disabled despite the preflight screen having no blockers.
- Post-merge Python/Node, API and Chromium workflows all completed successfully: runs 51886255945, 51886255907 and 51886255899. The controlled database benchmark run 51886256022 also succeeded. No deployment occurred.


## 2026-12-26 — Main run #31 and refreshed evidence catalogue

- Re-inspected main, open PRs, the controlled benchmark workflow, evidence catalogue, feasibility assessor, dashboard and documentation. Main's latest publication commit before this update was `83912dec1f6b150a1af263750523c1edd323abc1`; no PRs were open.
- Verified main-branch controlled benchmark run #31 (workflow ID `51923788205`) completed successfully. All 29 job steps passed, including both real database engine batches, paired-summary validation, catalogue publication, 3M/5M preflight generation and artifact upload.
- Downloaded artifact `17902970735`; GitHub reports SHA-256 `e3e0a09581f66f0198abd9ac15e33d970cf3884adfb10a4ee63bc5f5ef2d0f6f`. Inspected all 11 files. Both engine CSVs contain exactly 18 empirical rows: six agreed statements, three repetitions each; no TRUNCATE.
- Run #31 used PostgreSQL 17.12 and MySQL 8.4.13, sequentially on the same GitHub-hosted runner, each capped at 2 vCPU and 8 GiB RAM. It used one untimed warm-up and three measured repetitions per statement.
- Run #31 mean timings (ms): PostgreSQL SELECT 850.299, JOIN 990.168, COUNT 28.052, SUM 63.878, INSERT 162.304, UPDATE 35.331. MySQL SELECT 1,925.728, JOIN 1,757.763, COUNT 73.987, SUM 121.919, INSERT 71.719, UPDATE 35.001. These are one-run descriptive means, not a general ranking.
- Run #31 PostgreSQL COUNT and SUM showed high within-run coefficients of variation (31.13% and 26.87%). This is a reminder that three repetitions are a small sample and that means should be read alongside spread; no significance test or stable winner is claimed.
- Whole-engine-batch memory peaks: PostgreSQL 152,882,380 B; MySQL 599,680,614 B. Database data-volume growth: PostgreSQL 412,672,000 B; MySQL 159,804,618 B. Writable-layer growth was zero for both. Memory includes preparation, warm-up and all workloads; it is not per-query memory. Storage is measured at two batch boundaries.
- The refreshed catalogue contains 16 paired 1M timing sessions and 10 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30, #31). Run #31's 3M and 5M preflight reports each identify ten independent storage-observed sessions, one comparable runner profile and zero blockers. The 3M linear projection remains 1,179,009,756 B; 5M remains 2,358,019,512 B. These are screening estimates only. No 3M run was dispatched; 5M remains disabled.
- Updated README, BENCHMARK_SPEC, SCALE_FEASIBILITY and DESIGN to the run #31 catalogue state. Updated documentation regression tests to assert the new latest run and recompute mean, sample standard deviation and coefficient of variation from the latest repetition arrays.
- Verification limitation: repository CI has not yet run against this documentation/test update. No local full-suite run was possible in this connector-only editing environment. The prior main CI is not evidence for this new change.
- No deployment occurred. The manual 3M dispatch remains unavailable through the connected GitHub action set; the explicit confirmation and live guards were not bypassed.


## 2026-12-26 — PR #27 CI regression diagnosed and corrected

- Inspected the actual PR #27 Python workflow job log. The suite ran 153 tests and failed one documentation assertion because the test still expected the run #30 preflight wording while the updated report correctly identified run #31.
- Found a second stale sentence in the same scale report: it referred to nine storage-observed sessions even though the catalogue and projection section correctly reported ten.
- Updated the regression assertions and aligned the feasibility report, benchmark specification and design record with run #31 / ten storage-observed sessions. Historical run #30 entries in this log remain unchanged as history.
- No benchmark or deployment was initiated. The correction is on the existing PR branch and requires a fresh CI run before merge.


## 2026-12-28 — Run #33 empirical cohort review

### Completed
- Re-inspected the current main branch and confirmed the latest publication commit was `bf2bfa366a5341866f097cae95d3aac6ec0e1a38`, created by the benchmark publisher after successful workflow run #33.
- Downloaded and inspected the complete Actions artifact (artifact ID `18000070580`; SHA-256 `05a036ba94b6e2b3014a59a3485749c28331e71c44f395ae518fbd786883575b`).
- Confirmed both real database engines completed all six statements at 1M with three measured repetitions plus one warm-up; all 36 measured operation-level validation records passed.
- Recomputed per-statement means and within-run CV from the three raw repetitions. The dashboard's ≤10% CV rule withholds the PostgreSQL/MySQL comparison labels for SUM and UPDATE; the other four statements meet the rule for this cohort.
- Verified batch-memory samples, sampling spans, data-volume boundary observations, shared runner free-space observations and the 3M/5M preflight artifacts.
- Updated README and scale-feasibility documentation to the 18 paired / 12 storage-observed catalogue snapshot and added [RUN_33_RESULTS.md](RUN_33_RESULTS.md) with the measured values and limitations.

### Current evidence and constraints
- Latest successful paired run: #33, workflow ID `52169143701`, source revision `5a994abd6619cb0bcdb8207229ecb6176a977f5a`.
- 3M preflight is eligible for manual trial review only. It still requires an explicit workflow-dispatch confirmation and two live disk guards before destructive preparation.
- 5M remains disabled.
- The Pages workflow still skips deployment when the repository Pages API returns 404. No public deployment is claimed.
- PostgreSQL's official pgbench guidance cautions against interpreting tests lasting only a few seconds as reliable benchmarks; this fixed-operation classroom protocol remains exploratory despite the three repetitions and validation checks.

### Validation performed
- Parsed all 11 files from the downloaded run artifact.
- Independently recomputed six-operation means, sample standard deviations and CV values for both engines from the 36 raw measurements.
- Cross-checked the report's memory, storage, disk and scale-preflight values against the artifact JSON.
- No benchmark was dispatched during this documentation update; no new performance measurements were created.


## 2026-12-28 — Run #33 evidence synchronization and CI regression repair

### Completed
- Inspected the latest main commit, run #33's successful Actions job and artifact metadata, the current catalogue, documentation and failing CI logs.
- Confirmed run #33 completed against PostgreSQL 17.12 and MySQL 8.4.13: six measured statements, three repetitions each, and 36 passing operation-validation records.
- Synchronized the README, benchmark specification, scale-feasibility report and design record to the current run #33 catalogue snapshot. Corrected the scale report's storage-session count and preflight run reference.
- Replaced stale run #32 identifiers in documentation evidence tests and the Node catalogue test. CV assertions now read the current published values instead of pinning old run-specific values.
- Updated the Chromium catalogue test to check all six operation CV values from the newest catalogue session.

### CI failure evidence
- The post-run #33 main-branch Chromium workflow failed because one assertion still expected an older UPDATE CV of 38.17%; run #33 correctly publishes PostgreSQL UPDATE CV 16.63%.
- The first PR #37 CI attempt also exposed stale Node and Python documentation assertions for run #32, its workflow ID and the old 3M preflight wording.
- These browser, Node and documentation expectations have been repaired on PR #37. Fresh CI workflows are running; they are not yet claimed as passed.
- No benchmark was dispatched by this repair. No 3M experiment was started; 5M remains disabled.


## 2026-12-28 — Streaming Docker memory sampler

### Motivation
- Run #33 requested one-second samples but recorded approximately 2.001–2.008 second gaps. The prior loop launched a fresh `docker stats --no-stream` process synchronously for every observation, adding CLI/daemon request latency to each cycle.
- Docker's current official CLI documentation describes `docker stats` as a live stream and documents `--no-stream` as the one-shot mode. The stream is therefore the better fit for continuous batch observation.

### Changes on PR branch
- Keep one formatted Docker stats stream open for the duration of the engine benchmark.
- Timestamp and parse each emitted memory observation without launching a new stats process per sample.
- Keep one final one-shot memory observation after the benchmark process exits, so the batch endpoint is still sampled.
- Record the sampler mode explicitly in memory metadata and identify that disk snapshots are tied to stream updates plus boundaries.
- Add unit coverage for streaming-line parsing, timestamping and malformed values.

### Limitations
- The Docker daemon controls stream update cadence; a one-second target is not a real-time guarantee. Observed gaps remain mandatory evidence.
- Docker CLI memory usage on Linux subtracts cache. Transient peaks between updates may still be missed.
- No new empirical benchmark has yet exercised this branch. A fresh 1M run after merge is required before comparing its observed cadence with run #33.


## 2026-12-28 — Ignore Docker terminal frame-control-only records

### Failure investigation
- Re-inspected main at `36c2f359238b7443dae6904c57c3b896216dea1d`, merged PRs, the latest controlled benchmark run #35, and its failed job log.
- Run #35 initialized both real database services successfully, then failed before the SQL runner completed. The stream contained a standalone ANSI CSI erase-line record (`ESC[K`); stripping controls correctly reduced it to an empty string, but the collector still passed that empty frame update to the strict `MEM USAGE / LIMIT` parser.
- This differs from the earlier ANSI-prefix case: a valid measurement preceded by a control sequence must be parsed, while a control-only frame update must be ignored as no observation.

### Changes on the fix branch
- Make `append_memory_sample` return whether it appended a real observation.
- Ignore only records that become empty after terminal-control normalization.
- Keep non-empty malformed records as hard errors; do not fabricate or carry forward a previous measurement.
- Only take a host-disk snapshot when a valid memory observation was appended.
- Add tests for standalone `ESC[K`, whitespace after control removal, valid observations after ignored frames, and continued strict rejection of malformed payloads.
- Document the observed frame-update behavior and distinguish Docker CLI cache-adjusted memory from raw cgroup totals.

### Evidence and limits
- Failed main benchmark run #35: workflow `52219496931`; failed in the memory-stream loop before SQL workload completion. Its small diagnostic artifact is not empirical evidence.
- Python runner/API, API-only and static/browser workflows on the merged revision succeeded: `52219496891`, `52219496933` and `52219496911`. The controlled benchmark workflow itself failed.
- No new database measurements are added. Run #33 remains the latest successful published empirical cohort.
- No 3M dispatch or 5M run was attempted. No deployment was performed.


## 2026-12-28 — Run #36 published after streaming sampler integration

### Repository and workflow verification
- Re-inspected the current main history, merged PR #42, the successful paired benchmark workflow #36, its jobs, uploaded artifact and published catalogue commit.
- Run #36 (workflow `52241964192`) completed on the merged empty-frame parser revision `4084314dc624a56bdb3da9e1f684cd892a212c81`.
- Both real database containers initialized and ran sequentially: PostgreSQL 17.12 first, then MySQL 8.4.13. Each had 2 CPU cores and an 8 GiB memory ceiling on the same GitHub-hosted Ubuntu 26 x86_64 runner.
- The workflow completed the six-operation paired experiment, all validation, summary generation, catalogue publication, 3M/5M preflight generation and artifact upload. The 90-day artifact is `db-performance-lab-1m-52241964192`, ID `18028756234`, SHA-256 `a228f5e93a0af3901f12040821db96dd05d3b03df7ff59032b0aa4dfa1cfec9e`.

### Empirical result
- One million `sales_order` rows; 5,000 customers; 10,000 write-probe baseline rows.
- Six measured statements per engine (SELECT, JOIN, COUNT, SUM, INSERT, UPDATE), one untimed warm-up and three measured repetitions each.
- All 36 measured operation-level validations passed: complete SELECT/JOIN fetch counts, COUNT, prepared-data integer-cents SUM oracle, and 10,000 verified write rows for INSERT/UPDATE.
- The validated summary was published to `data/recorded-results.json` by commit `52364a308eefacac085942931a3760a757ba7e7e`.
- The full run-specific means, medians, CVs, raw repetitions, memory observations, host/storage boundaries and interpretation limits are recorded in `RUN_36_RESULTS.md`.

### Memory sampler evidence
- PostgreSQL: 45 valid observations over 23.563 s; minimum gap 0.499 s, maximum gap 2.064 s; sampled peak 151,728,947 B.
- MySQL: 49 valid observations over 25.557 s; minimum gap 0.499 s, maximum gap 2.058 s; sampled peak 604,084,633 B.
- Compared with run #33's 16 samples over 30.067 s (PostgreSQL) and 18 over 34.077 s (MySQL), the streaming collector increased observation density substantially. Maximum gaps still reached about 2.06 s, so a one-second maximum interval is not guaranteed and transient peaks can be missed.
- Docker CLI memory on Linux subtracts cache; this is not raw cgroup total memory. Memory scope is the entire engine batch, not individual queries.

### Scale preflight
- The artifact's 3M preflight counts 13 independent storage-observed sessions, one comparable runner profile, zero screening blockers and a projected additional combined volume of 1,179,009,756 B. Decision: `eligible_for_manual_trial_review`.
- This is not authorization or automatic dispatch. A separate manually confirmed 3M run still requires both live disk guards. No 3M run was started. 5M remains disabled.

### Verification and deployment
- Post-merge runner/API/live-client workflow `52241964152`: passed.
- Post-merge static dashboard/Chromium workflow `52241964153`: passed, including Chromium installation and browser interaction.
- API-only workflow `52241964181`: passed.
- Controlled benchmark workflow #36 `52241964192`: passed.
- GitHub Pages remains unconfigured/disabled; API remains undeployed. The static catalogue is published in the repository, but public live API mode is not available.

### Claim boundary
- One paired 1M session on a shared ephemeral hosted runner. The within-run repetitions are not independent experiment sessions. Cache state is not controlled. The schema and environment differ from the original four-engine dedicated-VM paper experiment.
- This is a focused partial replication / partial validation, not a validation of the paper's conclusions or a universal database ranking.


## 2026-12-28 — Run #36 browser regression and replication-matrix refresh

### Investigation
- Inspected the latest main commit, catalogue publication commit, Run #36 report, browser workflow jobs and full failing job log.
- The post-publication browser workflow `52250714483` failed in `test_recorded_results_renders_validated_catalogue`. Chromium installation and the other 12 browser tests succeeded.
- Exact failure: the test asserted that the newest catalogue entry had workflow number `33`, while the validated catalogue correctly placed Run #36 first. This was a stale test expectation, not a dashboard rendering or catalogue validation defect.

### Changes prepared on `fix/run36-browser-catalogue-regression`
- Replaced the hard-coded run-number assertion with a data-driven assertion against the latest catalogue entry and the rendered run metadata.
- Updated `REPLICATION_MATRIX.md` from 18/12 sessions and Run #33 to 19/13 storage-observed sessions and Run #36, matching the published catalogue, README, scale report and Run #36 report.
- No benchmark values, source data, dashboard UI, or deployment settings were changed.

### Verification and claim boundary
- The failing workflow log confirms 12 of 13 browser tests passed; the only failure was the obsolete `33` assertion.
- The corrected browser test has not yet run. CI must verify the branch before merge.
- No new database experiment was dispatched. Run #36 remains the latest validated empirical cohort.
- GitHub Pages remains disabled and the API remains undeployed.


## 2026-12-28 — Reconcile current memory cadence and latest-run design references

### Inspection
- Re-inspected `main` at `2c935c16c88f463e244d08cb88981816b162f201`, the latest catalogue and the Run #36 report before editing.
- Confirmed the post-merge Python/API/live-client and Chromium workflows for PR #43 completed successfully; the browser job installed Chromium and ran the browser suite.
- Found two stale design-contract statements: `DESIGN.md` still linked its latest empirical run section to Run #33, and both the design/spec text described Docker memory as sampled once per second even though Run #36 recorded maximum observed gaps above two seconds.
- The runner implementation requests a 1.0-second interval, uses a persistent Docker stats stream, timestamps each valid observation, and records actual minimum/maximum gaps plus a final one-shot observation. Docker's Linux CLI memory is cache-adjusted.

### Changes on `docs/run36-measurement-contract`
- Point the latest empirical run section to `RUN_36_RESULTS.md`, retaining Run #33 as an explicitly earlier cohort.
- Replace fixed-cadence wording with the requested interval versus observed-cadence distinction in `DESIGN.md` and `BENCHMARK_SPEC.md`.
- Clarify in `BENCHMARK_RUNNER.md` that host root-filesystem samples are taken when valid stream observations arrive and at batch boundaries, not on a guaranteed timer.
- Add documentation regression assertions for the current report link and honest sampling-cadence language.

### Claim boundary
- No SQL, timing boundary, benchmark data, memory samples, or scale authorization changed.
- No new database benchmark was dispatched. Run #36 remains the latest validated empirical cohort; 3M remains manual-review only and 5M remains disabled.
- This is a documentation/test consistency correction; fresh PR CI is required before merge.


## 2026-12-28 — Latest-run provenance in the recorded-results view

### Changes
- Added a native, collapsed disclosure below the latest validated empirical session.
- Populate it from the catalogue at runtime rather than duplicating experiment facts in the page: workflow/run ID, source revision, scale/schema, engine and driver versions, runner profile, container resource ceilings, warm-up/repetition policy, write-probe size, timing boundary, cache policy, memory scope and observed sampling gaps.
- Include shared host-root disk headroom only as a separately labelled infrastructure observation; it is not presented as database memory or a per-query metric.
- Render catalogue fields through DOM text nodes, not HTML interpolation.
- Preserve the existing editorial lab-notebook direction: no extra dashboard cards or competing actions. The disclosure is progressive detail for a user who needs to inspect or defend the latest experiment.

### Design review applied
- Re-read the wpgaurav/design-slop skill, symptom catalogue and before/after examples; used the real-evidence, honest-metrics, semantic-controls and whitespace/divider guidance.
- Re-read agshinrajabov/no-slop-design and samber/cc-skills frontend-design-deslop; retained the existing project direction rather than layering on another visual system.
- Current state uses one primary run action, native details/summary, compact definition-list rows and a responsive one-column provenance layout.

### Verification
- Added a Chromium test that opens the disclosure and checks source revision, engine versions, schema, repetitions, write-probe size, memory scope, observed sampling gap, sample count, runner CPU and host-disk scope against the actual catalogue.
- PR #45 merged after all checks passed on final head `ca3a69d368a712a41625c23c1b85af936ac23afc`; merge commit: `6524c01adad6c4a4af525031eca19c12825874ec`.
- Final PR checks: static/Chromium/browser run `52288422259` passed; runner/API/live-client tests `52288422221` passed; API contract/OpenAPI tests `52288422296` passed.
- Post-merge checks on main: static/Chromium/browser `52288557430` passed; runner/API/live-client `52288557369` passed; API contract/OpenAPI `52288557562` passed.
- The first browser attempt `52288192895` exposed a real formatting mismatch in the write-probe count. The display now uses the same Indian grouping convention as the rest of the panel; the final Chromium run passed.
- Pages workflow `52288557351` completed its configuration check but skipped the deploy job because Pages is still disabled for the repository. This is not a deployment success. The experimental API also remains undeployed.
- No new database benchmark was dispatched; Run #36 remains the latest validated empirical cohort.
- No SQL workload, benchmark values, catalogue sessions, ranking logic, scale eligibility or deployment behavior changed. This feature adds no new empirical evidence.


## 2026-12-28 — Keep waiting GitHub Actions runs active in the public console

### Finding
- GitHub's current workflow-runs REST documentation includes `requested`, `waiting` and `pending` as workflow status values in addition to `queued` and `in_progress`.
- The console backend previously treated only its own `dispatching` state, `queued` and `in_progress` as active. A run waiting for approval or runner capacity could therefore stop blocking a new dispatch after the five-minute cooldown expired.

### Changes
- Added one explicit active-state set covering `dispatching`, `requested`, `waiting`, `pending`, `queued` and `in_progress`; the singleton guard and active-run adoption path now share this definition.
- Updated the console status pill and monitoring copy so requested/waiting/pending runs are presented as awaiting a runner and remain monitored with the primary action disabled.
- Added an AppDeploy QA scenario with mocked waiting-run responses, plus Python source-contract tests for the full nonterminal state set and the UI state mapping.
- Corrected the design record to distinguish the intended public repository source from the still-protected production snapshot.

### Verification
- Final code revision before this documentation reconciliation: `900d5a23edf867df36b0a5109b5bc803a0dfc421`.
- Runner/API/live-client workflow #595 passed: 228 Python tests (15 skipped), runner CLI, API import/OpenAPI, and live-client mapping/ranking/CSV tests.
- API workflow #521 passed: API contract/job-lifecycle tests, OpenAPI generation and API container build/smoke test.
- Static/browser workflow #486 passed: static checks, five Node live-client tests and 15 Chromium browser tests, including mobile overflow checks.
- The new AppDeploy QA scenario is committed but has not been executed against production because the deployed AppDeploy snapshot is stale and the account connection remains a guest session.

### Remaining limitations
- Production AppDeploy snapshot version `1798461718439` remains protected and does not match the repository source. The production secret inventory still lacks `GITHUB_ACTIONS_TOKEN`; no deployment was attempted.
- No new database benchmark was dispatched in this development run. Run #37 remains the latest published paired 1M empirical cohort. The 3M path remains manually gated; 5M remains disabled.
- This change improves public dispatch state handling only. It does not add a new performance result or validate the paper's full four-engine conclusions.


## 2026-12-28 — Reconcile static-site deployment claims with GitHub Actions evidence

### Inspection
- Rechecked the repository's current main branch and latest push-triggered test workflows.
- The recorded Pages workflow attempt `52288557351` completed its configuration check, but skipped the deploy job because GitHub Pages was disabled for the repository. Passing static/browser CI is not a Pages deployment.
- Confirmed the Pages workflow file exists, but no later successful deploy run is evidenced in the current repository history.
- Rechecked the AppDeploy production app: deployment status is `ready` at snapshot `1798461718439`, but this is still the old protected snapshot. The production secret inventory is empty, and the connected AppDeploy session is a guest; no source synchronization or dispatch-token configuration was performed.

### Changes
- Corrected `README.md` and `DESIGN.md` so they distinguish a committed Pages workflow from a completed Pages deployment.
- Marked the GitHub Pages URL as intended/unverified until a deploy job succeeds.
- Kept the AppDeploy console's production deployment status distinct from repository source and from its missing GitHub Actions credential.

### Verification and claim boundary
- Repository files and latest workflow metadata were read from GitHub before editing.
- This is a documentation-integrity correction; it adds no new benchmark measurements and does not change benchmark code, results, scale eligibility or engine behavior.
- No deployment was attempted: the AppDeploy session is a guest and the required production `GITHUB_ACTIONS_TOKEN` is absent. No GitHub Pages dispatch action is available through the connected GitHub toolset in this run.
- Existing successful CI checks refer to the prior code revision; this documentation change was not independently executed through CI in this run.
