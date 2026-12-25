# Paper source notes and verification boundary

## Bibliographic record

- **Title:** Performance Comparison of Relational Database Management Systems for Processing Large Amounts of Text Data
- **Authors:** Kurniadi, Vivian Agatha Andrea; Jerry Panjaya; Kenny Jingga
- **Year / venue:** 2025, Procedia Computer Science, volume 269, pages 150–160
- **DOI:** [10.1016/j.procs.2025.08.268](https://doi.org/10.1016/j.procs.2025.08.268)
- **Publisher record:** [ScienceDirect](https://www.sciencedirect.com/science/article/pii/S1877050925026134)

The current indexed bibliographic record verifies the title, authors, venue, pages and DOI. The DOI resolver/publisher page was not accessible during the 25 December 2026 review. The indexed record did not provide the full experimental methods.

## Library file inspection

The Library item named `Performance Comparison of Relational Database Management Systems for Processing Large Amounts of Text Data.pdf` is an approximately ten-slide PES research presentation, not the original publisher article.

The deck's overview slides state:
- Four DBMS labels: MySQL, PostgreSQL, SQL Server and Oracle.
- Six SQL statements: SELECT, JOIN, COUNT, SUM, INSERT and UPDATE.
- Two intended performance metrics: execution time and memory consumption.

However, the deck explicitly leaves the following fields as placeholders:
- Exact engine versions.
- Dataset sizes / record counts.
- Hardware and operating system.
- Default versus tuned configuration.
- Measurement units and method details.
- Published performance values.

Its result charts are empty and it explicitly warns against estimating paper values. Therefore none of those placeholders have been filled by inference in this repository.

## What remains unverified from the original article

Until the original full text is obtained, do not assert:
- Exact DBMS editions or versions tested.
- Exact hardware, operating system, CPU, memory or storage.
- Exact dataset row counts or text payload distributions.
- Indexes, constraints, schema details or configuration.
- Cache state, warm-up/cold-start policy or repetition count.
- Exact timing boundary, memory measurement method or units.
- Any numerical result or ranking reported by the authors.

The project must not convert the presentation deck's placeholders into paper facts.

## Lab implementation and deviations

The current lab's empirical hosted workflow uses PostgreSQL and MySQL only, on a GitHub-hosted runner with each database container limited to 2 vCPU and 8 GiB RAM. It uses a simplified synthetic customer/sales_order/write_probe schema, one untimed warm-up, three measured repetitions and six statements grouped into four categories. Client-observed timings include complete SELECT/JOIN fetch, scalar COUNT/SUM fetch and commit for INSERT/UPDATE. Actions records peak database-container memory over the entire engine batch, not per query.

The current main-branch catalogue contains thirteen paired 1M sessions, seven with complete database-specific storage observations. A 3M preflight is eligible for manual review only; no 3M experiment has been completed. 5M remains disabled.

These differences mean the project is a **focused partial replication / validation exercise**, not a full reproduction or validation of the paper. Keep actual lab observations separate from published-paper findings.
