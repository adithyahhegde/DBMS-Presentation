# Design direction — DB Performance Lab

## Product and audience

This is a classroom research companion for an MBA DBMS presentation. The primary user is a student or faculty member trying to understand a controlled RDBMS comparison quickly. The interface should answer four questions in order:

1. What is being compared?
2. What conditions can I change?
3. What did this particular simulation produce?
4. What can and cannot be concluded from it?

This is a working instrument, not a marketing landing page.

## Visual concept: editorial lab notebook

The interface uses a warm paper canvas, dark ink, a restrained database-green accent and a small rust warning colour. A serif display face gives the research title an editorial quality; a neutral sans-serif handles controls and explanatory text; a mono face is reserved for labels and measurements.

The layout is intentionally asymmetric: a narrow experiment-control rail sits beside the results workspace. Horizontal rules and whitespace create hierarchy. Panels are reserved for independent analytical units rather than wrapping every paragraph in a card.

## Design decisions

- No generic purple/blue gradient hero, glow, glass panels, emoji-led navigation or decorative motion.
- Avoid card soup, nested containers, thick borders on rounded surfaces and ornamental shadows.
- Use one clear primary action: Run simulation.
- Put the simulation disclaimer before the results, not in a footnote.
- Use horizontal bars because database systems are categorical and execution time is a magnitude comparison; do not connect unrelated categories with a line.
- Use explicit database names and operation labels rather than placeholder content.
- Keep controls next to the results they affect.
- Use semantic labels, table headers, visible focus styles and a reduced-motion fallback.
- Mobile layout reflows the controls above the result area and keeps the table horizontally scrollable rather than clipping its columns.
- Keep the page lightweight: static HTML, CSS and browser JavaScript; no charting framework for a single compact chart.

## Truth and evidence rules

- All simulator outputs are synthetic and must be labelled illustrative.
- Identical settings must produce identical outputs; avoid random variation that could be mistaken for measured run-to-run noise.
- Make model assumptions visible in plain language and distinguish teaching constants from paper-derived parameters.
- Never copy simulator values into a paper-results slide as if measured by the authors.
- Do not claim that one RDBMS is universally fastest.
- The published paper is the source for its own setup and findings. The website is an independent teaching illustration, not a replication.
- Any future real experiment must document database versions, hardware, schema, dataset, query definitions, indexes, repetitions, cache/warm-up controls and measurement method.

## Anti-AI-slop research

This project applies practical guidance from these public GitHub projects:

- [wpgaurav/design-slop](https://github.com/wpgaurav/design-slop) — use its symptom catalog and before/after examples to check hierarchy, card overuse, unsupported proof, accessibility, responsive behavior and maintainability.
- [agshinrajabov/no-slop-design](https://github.com/agshinrajabov/no-slop-design) — research the audience and task before styling; make explicit visual decisions instead of falling back to a generic template.
- [samber/cc-skills — frontend-design-deslop](https://github.com/samber/cc-skills) — use a product-specific visual direction, consistent design tokens, accessible interactions and restrained motion.

## Review checklist for each iteration

- [ ] Does the first screen explain the research task without generic marketing copy?
- [ ] Are all values clearly identified as simulated or empirical?
- [ ] Does each chart encode a real comparison and have a readable textual equivalent?
- [ ] Does every control change the results it claims to change?
- [ ] Are loading, empty, invalid-selection and completed states clear?
- [ ] Can the main workflow be completed by keyboard?
- [ ] Is the page usable at narrow mobile widths and browser zoom?
- [ ] Does reduced-motion preference remove nonessential movement?
- [ ] Have decorative containers, fake proof, redundant labels and unnecessary dependencies been removed?
- [ ] Are all claims and paper links traceable to the source?


## 2026-12-24 interaction-state review

The simulation calculation is synchronous and local, so it should not pretend to perform a delayed server request. The run control validates that at least two systems are selected, rejects non-finite or non-positive model outputs, and always restores the button in a `finally` path. The run-status text is exposed with `role="status"` and `aria-live="polite"`. A failed calculation clears the chart and table to avoid leaving stale results looking current.

This is a defensive state path, not evidence that a real server or database has failed. The model remains local and deterministic.


## Focused study scope (2026-12-24)

The classroom demonstration now uses four workload categories represented by five selectable tests: simple SELECT, SELECT + JOIN, COUNT/SUM, INSERT and UPDATE. TRUNCATE is excluded from the main flow. Dataset controls are limited to 1M, 3M and 5M target fact-table rows. This is a focused partial-validation scope, not the paper's full eight-workload experiment.

The result panel still shows deterministic illustrative values. The benchmark specification and planned API contract are documented separately; neither document means live execution exists. Do not label the current simulation as a real benchmark.


## Live API interaction contract (2026-12-24)

The dashboard separates illustrative and live modes with one compact selector. Live mode progressively reveals an API URL and session-only bearer token, restricts engines to PostgreSQL/MySQL, checks service and engine configuration, submits fixed workload IDs, polls status and renders API-returned observations. COUNT and SUM are ranked separately. The export switches to raw measurement CSV. Memory is shown as unavailable rather than substituting illustrative estimates. No credential is persisted by the page. Remote APIs must use HTTPS. The dashboard cannot prepare remote schemas or provision database credentials. No live deployment is configured.

### Anti-slop verification applied

- **wpgaurav/design-slop:** reviewed `SKILL.md`, symptom catalogue and before/after examples. Kept one primary action, whitespace/hairline hierarchy and a meaningful results table; avoided new cards and decorative UI. Corrected the more important trust failure: clear separation between illustrative values and actual observations.
- **agshinrajabov/no-slop-design:** retained the existing project direction rather than adding a second visual language; live configuration is a progressive disclosure.
- **samber/cc-skills frontend-design-deslop:** retained project typography/tokens, added loading/error/partial states, ranked numbers per workload and avoided decorative motion or gradients.

This is a source-level design audit. Rendered browser and assistive-technology review remain unverified.


The live results view now changes its labels to observed timings and explicitly marks memory as not measured. Partial results from only one engine for a workload are not assigned a winner or relative index; the table reports that no comparison is available.


## Browser verification added (2026-12-24)

The dashboard now has an automated Chromium journey suite covering the simulation result and provenance CSV, switching modes without stale results, a mocked live API job through raw CSV export, and a 375 px page-overflow check. The live journey uses mocked API responses; it validates browser integration and rendering, not real database connectivity or benchmark performance. The live controls are locked while a submitted job is in progress so changing modes cannot relabel a result mid-run.


## Controlled GitHub Actions execution path (2026-12-24)

The dashboard remains a teaching interface with a distinct optional live API mode. A separate Actions workflow now provisions PostgreSQL 17 and MySQL 8.4 as disposable services on a public-repository runner. Each service container is limited to 2 vCPU and 8 GiB RAM; engines run sequentially and their order alternates between workflow runs. The initial target is 1M sales-order rows only, with one untimed warm-up and three measured repetitions for SELECT, JOIN, COUNT, SUM, INSERT and UPDATE.

The data loader uses the same deterministic generator for both engines and refreshes optimizer statistics outside the timed queries. INSERT uses a key range after the baseline rows so each measured insert is valid and repeatable. The workflow exports raw measurements and engine metadata, plus a one-second-sampled peak database-container memory observation for the whole engine batch. That memory value is not a per-query metric.

The Actions path is a real, ephemeral experiment, not a deployed API and not automatically connected to the dashboard. It compares two engines only and differs from the paper's full four-engine environment. Do not publish results until the current Actions run completes and its artifact is inspected.


## Recorded empirical results view (2026-12-24)

The recorded-results section is a plain table and a short status line, not a second dashboard inside the dashboard. It loads only the validated static catalogue generated by the paired Actions workflow. Its empty state explicitly says no validated session has been published; its failure state does not fall back to illustrative data. It shows six operation means, source workflow link and batch-level memory with the scope stated next to it. The full raw CSV and metadata remain in the linked Actions artifact. This follows the Design Slop before/after example for fake dashboard proof: display only measurements the workflow can produce and preserve the source trail.

The catalogue currently starts empty and will be populated only after a successful benchmark workflow on main. The browser test suite verifies both a mocked populated catalogue and the actual empty state. GitHub Pages remains a separate repository setting and is not claimed as deployed.
