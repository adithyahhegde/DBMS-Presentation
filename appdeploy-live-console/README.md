# Live benchmark console source

This folder contains the source for the AppDeploy companion console. It uses the existing controlled GitHub Actions workflow as its execution service.

## Deployment configuration

Store a fine-grained personal access token as the encrypted AppDeploy secret `GITHUB_ACTIONS_TOKEN`. Restrict it to the repository `adithyahhegde/DBMS-Presentation` and grant only **Actions: Read and write**. Do not put the token into frontend source.

The console requires AppDeploy authentication. It starts only the validated 1M-row paired workflow, with PostgreSQL 17 and MySQL 8.4 service containers, and does not expose arbitrary SQL, database credentials, 3M dispatch or 5M dispatch.

## Execution and evidence

The console correlates its unique request ID with a GitHub Actions run, follows workflow status, and retrieves only the matching run from the published `data/recorded-results.json` catalogue after a successful workflow. The rendered measurements are client-observed SQL timings with per-repetition validation. Memory is reported at the whole-engine-batch scope, not per query.

This is a focused partial replication, not the paper's four-engine VM experiment. The public research dashboard remains at https://adithyahhegde.github.io/DBMS-Presentation/.
