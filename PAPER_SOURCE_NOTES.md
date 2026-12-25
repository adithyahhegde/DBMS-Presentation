# Original paper: verified methodology and replication boundary

## Bibliographic record and access

- **Title:** Performance Comparison of Relational Database Management Systems for Processing Large Amount of Text Data
- **Authors:** Kurniadi, Vivian Agatha Andrea, Jerry Panjaya and Kenny Jingga
- **Year / venue:** 2025, *Procedia Computer Science*, volume 269, pages 150–160
- **DOI:** [10.1016/j.procs.2025.08.268](https://doi.org/10.1016/j.procs.2025.08.268)
- **Publisher full text:** [ScienceDirect article](https://www.sciencedirect.com/science/article/pii/S1877050925026134)
- **Access checked:** 26 December 2026. The publisher page exposed the article text and methodology sections during this review.

The PDF in the ChatGPT Library with the same title is still a ten-slide PES presentation deck, not the publisher article. Its placeholders must not be confused with the now-accessible article text.

## What the article reports

### Systems and environment

The article compares four systems:

- MySQL 8.0.37
- PostgreSQL 13.0
- Microsoft SQL Server 2019 Update 30 (15.0.4415.2)
- Oracle Database 19c

It reports Python 3.9 and Oracle VirtualBox 7.0.14. The host is described as Windows 11 with a 12th-generation Intel Core i9-12900H at 2.50 GHz, 16 GB RAM and a 1 TB NVMe WD PC SN735 drive. Each database VM is configured with 2 CPU cores, 8 GB RAM and 60 GB storage. The article identifies Red Hat Enterprise Linux 7.9 for the Oracle, MySQL and PostgreSQL VMs, and Windows 11 for the SQL Server VM.

These are the article's reported specifications, not the hardware used by this repository's hosted Actions experiments.

### Dataset and schema

The article describes a Faker-generated grocery-store/invoice dataset normalized to Third Normal Form. It reports these row counts:

| Table | Rows reported |
|---|---:|
| sales_order | 5,000,000 |
| sales_order_detail | 13,550,551 |
| sales_order_payment | 5,000,000 |
| cashier | 20 |
| customer | 5,000 |
| product | 1,000 |
| supplier | 100 |
| product_image | Varies from 1M to 5M by experiment |

The tested scale points are 1M, 2M, 3M, 4M and 5M records. The article's use of “dataset size” is not a single uniform row count across every table; table-specific counts above matter when describing the experiment.

### Workloads and repetition policy

The results section describes eight operations:

1. Basic SELECT over sales_order.
2. SELECT with one LEFT JOIN to customer on customer_id.
3. SELECT with two LEFT JOINs to customer and cashier on customer_id and cashier_id.
4. SELECT COUNT(*) on sales_order.
5. SELECT SUM(sales_amount), grouped by receipt_number, on sales_order_detail.
6. INSERT through a stored procedure that loops static values into product_image.
7. UPDATE of the previously inserted product_image rows, also through a stored procedure.
8. TRUNCATE of product_image through a stored procedure, including identity reset.

Each query is reported as executed three times, with average response time and memory consumption presented. The article says its runner restarts the Python process between runs and describes this as a cold start with no warm-up. It does not describe a database-server restart or an independently verified buffer-cache / OS page-cache flush. Therefore “Python process restart” is the defensible description; do not upgrade it into proof of a fully cold database cache.

### Timing and memory measurement boundary

The host-side Python scripts connect to the database VMs and execute the tests. The article's limitations section explicitly notes that its measured response time includes connection establishment, query execution and result handling. It is therefore not a pure server-side SQL execution timer.

The article says the benchmark script measures process time and memory consumption, but the accessible method text does not precisely identify the memory API, whether the value is Python-process or database-process memory, sampling interval, units, or per-query attribution procedure. Those details remain unverified from the article text.

### Article limitations

The authors state that all VMs and tests ran on one physical host, so the environment does not reproduce independently hosted production systems. They used host-only networking, which reduces external network delay but also differs from ordinary remote deployment. They also report a single client connection rather than concurrent-user testing.

The article additionally includes an RDBMS cost comparison. Cost is outside this lab's agreed scope.

## What this lab implements instead

The repository's empirical hosted workflow currently supports PostgreSQL and MySQL only. It uses PostgreSQL 17.12 and MySQL 8.4.13 in sequential service containers on one ephemeral GitHub-hosted runner, each capped at 2 vCPU and 8 GiB RAM. It uses a simplified synthetic customer / sales_order / write_probe schema, not the article's normalized eight-table grocery dataset.

The lab groups its dashboard into four categories but measures six statements: SELECT, one LEFT JOIN, COUNT, SUM, INSERT and UPDATE. It excludes the article's second-LEFT-JOIN operation and TRUNCATE. INSERT and UPDATE use a prepared 10,000-row write_probe batch rather than the article's product_image stored procedures.

The lab's hosted workflow runs one untimed warm-up and three measured repetitions at 1M. Its timing boundaries are explicit: complete client fetch for SELECT/JOIN, scalar fetch for COUNT/SUM, and commit for INSERT/UPDATE. Its Docker memory metric is a one-second-sampled peak across the entire engine batch (preparation, warm-up and measurements); it is not comparable to the article's insufficiently specified memory method and is not per-query memory.

The lab uses a fixed 1M scale for automatic runs. Its 3M path is manual and guarded; 5M is disabled pending further evidence. The article reports all five scales from 1M to 5M.

## Claim boundary

This is a **focused partial replication / partial validation**, not a full reproduction or validation of the paper's four-engine findings. The article's full methodology is now available and the differences above should be described directly rather than calling those paper fields unknown. Do not import the paper's reported rankings into the lab's results, and do not claim that two-engine hosted measurements validate the authors' conclusions.
