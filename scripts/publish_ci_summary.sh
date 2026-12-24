#!/usr/bin/env bash
# Publish one validated run against the latest main catalogue, retrying safe push races.
set -euo pipefail

run_url="${1:?run URL required}"
artifact_url="${2:?artifact URL required}"
branch="main"

git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

for attempt in 1 2 3; do
  git fetch origin "$branch"
  git reset --hard "origin/$branch"

  # Rebuild from the newest catalogue on every attempt. The publisher is
  # idempotent if a prior push succeeded but the workflow did not observe it.
  python scripts/publish_ci_summary.py \
    --summary results/paired-summary.json \
    --manifest data/recorded-results.json \
    --run-url "$run_url" \
    --artifact-url "$artifact_url"

  git add data/recorded-results.json
  if git diff --cached --quiet; then
    echo "This workflow run is already present in the recorded-results catalogue."
    exit 0
  fi

  git commit -m "data: publish benchmark run ${GITHUB_RUN_ID:-unknown}"
  if git push origin "HEAD:$branch"; then
    echo "Published benchmark run ${GITHUB_RUN_ID:-unknown}."
    exit 0
  fi

  echo "Catalogue push raced with another update; retrying from origin/$branch (attempt $attempt)." >&2
done

echo "Could not publish after three fetch/rebase-by-rebuild attempts." >&2
exit 1
