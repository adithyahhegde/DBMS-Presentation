# Live benchmark console

**Production URL:** https://db-performance-lab-live-console-4b2v93.v2.appdeploy.ai/

This folder contains the deployed AppDeploy companion console source. It uses the existing controlled GitHub Actions workflow as its execution service. The production deployment is ready; live dispatch remains disabled until the encrypted GitHub token secret is submitted.

## Deployment configuration

Store a fine-grained personal access token as the encrypted AppDeploy secret `GITHUB_ACTIONS_TOKEN`. Restrict it to the repository `adithyahhegde/DBMS-Presentation` and grant only **Actions: Read and write**. Do not put the token into frontend source.

The console requires AppDeploy authentication. It starts only the validated 1M-row paired workflow, with PostgreSQL 17 and MySQL 8.4 service containers, and does not expose arbitrary SQL, database credentials, 3M dispatch or 5M dispatch.

## Execution and evidence

The console correlates its unique request ID with a GitHub Actions run, follows workflow status, and retrieves only the matching run from the published `data/recorded-results.json` catalogue after a successful workflow. The rendered measurements are client-observed SQL timings with per-repetition validation. Memory is reported at the whole-engine-batch scope, not per query.

This is a focused partial replication, not the paper's four-engine VM experiment. The public research dashboard remains at https://adithyahhegde.github.io/DBMS-Presentation/.


## Production readiness

The AppDeploy production deployment completed successfully with no reported frontend errors, network errors or backend errors in its QA snapshot. The console can be opened and requires AppDeploy sign-in. The **Start real benchmark** action additionally requires the GitHub token secret to be submitted in AppDeploy; the token must never be committed or pasted into chat.
