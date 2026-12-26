# Design direction — DB Performance Lab

## Product and audience

The DB Performance Lab is a classroom research companion for an MBA DBMS presentation. Its audience is a student or faculty member who needs to understand a focused, controlled PostgreSQL/MySQL comparison and its limits quickly.

The primary journey is:

1. Identify the evidence source: illustrative, recorded empirical, or optional API-backed live execution.
2. Configure a small, relevant workload and dataset.
3. Run or inspect the corresponding result.
4. Understand what the measurements support and what they do not.

This is a research instrument, not a marketing landing page. Evidence labels must remain visible wherever values are shown.

## Visual direction

**Editorial lab notebook:** precise, restrained, readable, presentation-friendly.

The interface uses a warm paper canvas, dark ink, a restrained database-green accent and a small rust warning colour. A serif display face gives the research title an editorial quality; a neutral sans-serif handles controls and explanatory text; a mono face is reserved for labels and measurements.

The composition is intentionally asymmetric: a compact experiment-control rail sits beside the results workspace. Whitespace, alignment and horizontal rules establish hierarchy. Panels are reserved for independent analytical units; ordinary explanatory content stays on the canvas.

## Interface decisions

- One context-aware primary action: **Run simulation** in illustrative mode or **Run live benchmark** in API mode. Do not show competing primary actions.
- Four workload categories only: Simple SELECT, SELECT + JOIN, Aggregation (COUNT and SUM), and Write (INSERT or UPDATE). These expand to six separately timed SQL statements. INSERT and UPDATE are selectable operations within one Write category; they are not separate top-level categories.
- TRUNCATE is excluded from the main dashboard.
- Dataset controls may show 1M, 3M and 5M as target scales, but availability must reflect the actual execution path: 1M is the automatic hosted scale; 3M is manually gated by evidence preflight, explicit confirmation and two live disk guards; 5M is disabled.
- Use horizontal bars for categorical execution-time comparisons. Do not connect unrelated workload categories with a line.
- Use explicit engine names, operation labels, units and evidence provenance.
- Keep controls beside the results they affect.
- Use semantic labels, table headers, visible focus styles and a reduced-motion fallback.
- At narrow widths, reflow controls above results and keep wide tables horizontally scrollable rather than clipping columns.
- Keep the page lightweight: static HTML, CSS and browser JavaScript; no charting framework for a single compact comparison.

## Evidence and measurement rules

- Simulator outputs are synthetic, deterministic teaching values and must be labelled illustrative. They are never database measurements.
- Recorded empirical results are accepted only from validated paired PostgreSQL/MySQL GitHub Actions runs and retain links to source workflows and raw artifacts.
- The optional API mode requires an externally deployed API and prepared databases. It is not deployed by this repository. Its memory field is unavailable; never substitute simulated estimates.
- Hosted Actions timing is client-observed: SELECT/JOIN include complete result fetch, COUNT/SUM include scalar result fetch, and INSERT/UPDATE include commit.
- Hosted Actions memory is a one-second-sampled peak of each database container across the entire engine batch, including preparation, warm-up and measured workloads. It is not attributable to an individual SQL statement.
- Database-volume growth uses two boundary snapshots of the exact data mount, not continuous peak disk usage. Host free space is shared infrastructure, not database-specific memory or storage.
- Do not claim that one RDBMS is universally fastest. A single run is descriptive; variability and environment limits must remain visible.
- The project is a **focused partial replication / partial validation**, not a full reproduction or validation of the original paper's four-engine findings.

## Research and design guidance

The existing product direction was reviewed against these public references:

- [wpgaurav/design-slop](https://github.com/wpgaurav/design-slop) — apply the SKILL.md load contract, symptom catalogue and before/after examples. Prefer whitespace and hairline dividers over repeated cards; remove unsupported proof and verify real states.
- [agshinrajabov/no-slop-design](https://github.com/agshinrajabov/no-slop-design) — establish the artifact, audience and primary task before styling; make deliberate choices and audit actual states.
- [samber/cc-skills — frontend-design-deslop](https://github.com/samber/cc-skills/tree/main/skills/frontend-design-deslop) — preserve a project-specific design direction, tokens, component state coverage, accessibility and responsive behavior.

The current visual language remains appropriate for a technical research dashboard. These references do not require a redesign or a new visual system. The practical application is to keep hierarchy functional, preserve evidence provenance, and test rendered behavior rather than decorate the page.

## Interaction and accessibility

- The illustrative calculation is synchronous and local; it must not pretend to perform a delayed server request.
- Validate that at least two systems are selected and reject non-finite or non-positive model outputs.
- Restore the primary action in a `finally` path. Expose run status with `role="status"` and `aria-live="polite"`.
- Clear stale chart and table output when a new calculation fails.
- In API mode, progressively reveal the API URL and session-only bearer token, restrict engines to PostgreSQL/MySQL, check service and engine configuration, submit fixed workload IDs, poll status and render API-returned observations.
- Lock live controls while a submitted job is in progress so a mode change cannot relabel a result mid-run.
- Require HTTPS for remote APIs. Do not persist credentials. The dashboard cannot provision databases or prepare remote schemas.
- Make keyboard focus visible, preserve semantic table structure, support reduced motion and test at narrow mobile widths and browser zoom.

## Current evidence snapshot — 26 December 2026

Current catalogue: 16 paired 1M timing sessions; 10 storage-observed sessions (#16, #17, #18, #25, #26, #27, #28, #29, #30, #31). Latest successful paired run: #31 (workflow run ID 51923788205).

Run #30 executed PostgreSQL 17.12 and MySQL 8.4.13 with one untimed warm-up and three measured repetitions for each of six statements. Its whole-engine-batch peak memory was 157,181,542 B for PostgreSQL and 597,373,747 B for MySQL. Database-volume growth was 412,923,044 B and 159,804,618 B respectively; writable-layer growth was zero for both. These are run-specific observations, not stable rankings.

The refreshed 3M preflight generated by run #31 is eligible for manual trial review, with ten independent storage-observed sessions, one comparable runner profile, zero blockers, a 4,200,000,000-byte fixed reserve and a 1,179,009,756-byte linear projected additional combined data volume. This is a screening result, not an execution authorization or capacity guarantee. No 3M empirical result is published. The 3M workflow requires explicit confirmation and two live disk guards. 5M remains disabled.

## Paper source and claim boundary

The publisher full text for the 2025 paper is accessible and was reviewed on 26 December 2026: [ScienceDirect article, DOI 10.1016/j.procs.2025.08.268](https://www.sciencedirect.com/science/article/pii/S1877050925026134). See `PAPER_SOURCE_NOTES.md` and `BENCHMARK_SPEC.md` for the verified article setup and a detailed deviation table.

The lab uses two engines, a simplified synthetic schema, one LEFT JOIN, ungrouped SUM, prepared write-probe batches, one warm-up, and whole-batch Docker memory. It does not reproduce the paper's four-engine VirtualBox environment, grocery-store 3NF schema, second JOIN, stored-procedure workloads or full scale sweep. The paper's own results must not be imported into the lab catalogue.

## Verification record

The automated Chromium journey suite covers the simulation result and provenance CSV, mode switching without stale results, a mocked live API job through raw CSV export, and a 375 px page-overflow check. The live journey uses mocked API responses; it validates browser integration and rendering, not real database connectivity or performance.

The benchmark workflow separately executes real PostgreSQL/MySQL containers on GitHub-hosted runners. The browser dashboard does not automatically consume those workflow artifacts as live API responses; recorded empirical results are loaded from the validated static catalogue.

The dashboard remains a distinct teaching and evidence-inspection interface. GitHub Pages is not enabled and the API is not deployed.


## Latest empirical run — #31

Run #31 (workflow 51923788205) used PostgreSQL 17.12 and MySQL 8.4.13, one untimed warm-up and three measured repetitions per statement. Mean client-observed timings in milliseconds: PostgreSQL SELECT 850.299, JOIN 990.168, COUNT 28.052, SUM 63.878, INSERT 162.304, UPDATE 35.331; MySQL SELECT 1,925.728, JOIN 1,757.763, COUNT 73.987, SUM 121.919, INSERT 71.719, UPDATE 35.001. PostgreSQL COUNT and SUM coefficients of variation were 31.13% and 26.87%, respectively, illustrating the limits of three within-run repetitions. Whole-engine-batch peak memory was 152,882,380 B for PostgreSQL and 599,680,614 B for MySQL; this includes preparation, warm-up and all measured statements and is not per-query memory. Database-volume growth was 412,672,000 B and 159,804,618 B respectively; writable-layer growth was zero for both. These are single-run observations, not stable rankings.
