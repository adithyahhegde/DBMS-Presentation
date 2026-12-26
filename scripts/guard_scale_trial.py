#!/usr/bin/env python3
"""Fail-closed live disk guard for a manually reviewed 3M paired trial."""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ENGINES = ("postgresql", "mysql")
BASE_SCALE = 1_000_000
TARGET_SCALE = 3_000_000
DEFAULT_RESERVE_BYTES = 4_200_000_000


def _valid_int(value: object, *, minimum: int = 0) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def validate_preflight(preflight: dict, reserve_bytes: int = DEFAULT_RESERVE_BYTES) -> dict:
    """Validate the complete assessor contract before trusting its projection."""
    if not isinstance(preflight, dict) or preflight.get("record_type") != "scale_feasibility_preflight":
        raise ValueError("Preflight report type is invalid.")
    if preflight.get("target_scale_rows") != TARGET_SCALE or preflight.get("base_scale_rows") != BASE_SCALE:
        raise ValueError("Only a 1M-to-3M preflight can guard this trial.")
    if preflight.get("decision") != "eligible_for_manual_trial_review" or preflight.get("blockers") != []:
        raise ValueError("Scale preflight is blocked or contains blockers.")
    if reserve_bytes != DEFAULT_RESERVE_BYTES:
        raise ValueError("The 3M guard reserve is fixed by policy and cannot be overridden.")
    required = preflight.get("required_independent_storage_sessions")
    observed = preflight.get("independent_storage_sessions")
    ids = preflight.get("workflow_run_ids")
    revisions = preflight.get("source_revisions")
    if not _valid_int(required, minimum=3) or not _valid_int(observed, minimum=required):
        raise ValueError("At least three independent storage-observed sessions are required.")
    if not isinstance(ids, list) or len(ids) != observed or any(not isinstance(x, str) or not x.strip() for x in ids) or len(set(ids)) != len(ids):
        raise ValueError("Preflight workflow IDs must uniquely identify every counted session.")
    if not isinstance(revisions, list) or len(revisions) != observed or any(not isinstance(x, str) or len(x) != 40 for x in revisions):
        raise ValueError("Preflight source revisions must identify every counted session.")
    versions = preflight.get("engine_versions")
    if not isinstance(versions, dict) or set(versions) != set(ENGINES):
        raise ValueError("Preflight must identify both database engine versions.")
    for engine in ENGINES:
        if not isinstance(versions[engine], list) or len(versions[engine]) != 1 or not isinstance(versions[engine][0], str) or not versions[engine][0].strip():
            raise ValueError(f"Preflight must establish one exact {engine} version.")
    signatures = preflight.get("method_signatures")
    if not isinstance(signatures, list) or len(signatures) != 1:
        raise ValueError("Preflight sessions must share one benchmark method signature.")
    growth = preflight.get("worst_observed_1m_volume_growth_bytes")
    if not isinstance(growth, dict) or set(growth) != set(ENGINES):
        raise ValueError("Preflight lacks per-engine storage growth evidence.")
    for engine in ENGINES:
        if not _valid_int(growth[engine]):
            raise ValueError(f"Invalid projected growth evidence for {engine}.")
    projection = preflight.get("screening_projection")
    if not isinstance(projection, dict):
        raise ValueError("Preflight screening projection is missing.")
    if projection.get("safety_reserve_bytes") != DEFAULT_RESERVE_BYTES:
        raise ValueError("Preflight safety reserve differs from the fixed guard policy.")
    expected_projection = sum(growth[e] * (TARGET_SCALE // BASE_SCALE - 1) for e in ENGINES)
    if projection.get("projected_additional_combined_volume_bytes") != expected_projection:
        raise ValueError("Preflight projected growth does not match its per-engine evidence.")
    return {"workflow_run_ids": ids, "source_revisions": revisions, "growth": growth,
            "projected_total_bytes": expected_projection, "reserve_bytes": DEFAULT_RESERVE_BYTES}


def assess_live_capacity(preflight: dict, free_bytes: int, remaining_engines: list[str], reserve_bytes: int = DEFAULT_RESERVE_BYTES) -> dict:
    evidence = validate_preflight(preflight, reserve_bytes)
    if not _valid_int(free_bytes):
        raise ValueError("Live free-space observation is invalid.")
    if not remaining_engines or len(set(remaining_engines)) != len(remaining_engines) or any(e not in ENGINES for e in remaining_engines):
        raise ValueError("Remaining engines must be a non-empty unique subset of PostgreSQL and MySQL.")
    projected = sum(evidence["growth"][engine] * (TARGET_SCALE // BASE_SCALE - 1) for engine in remaining_engines)
    required_free = projected + evidence["reserve_bytes"]
    return {
        "record_type": "live_scale_capacity_guard",
        "result_type": "live_host_free_space_check_not_capacity_guarantee",
        "target_scale_rows": TARGET_SCALE,
        "remaining_engines": remaining_engines,
        "preflight_workflow_run_ids": evidence["workflow_run_ids"],
        "preflight_source_revisions": evidence["source_revisions"],
        "projected_additional_database_volume_bytes": projected,
        "safety_reserve_bytes": evidence["reserve_bytes"],
        "required_free_bytes": required_free,
        "observed_live_root_free_bytes": free_bytes,
        "decision": "pass" if free_bytes >= required_free else "blocked",
        "claim_boundary": "A live free-space check and linear storage projection are safeguards, not a capacity guarantee or measured 3M footprint.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", type=Path, required=True)
    parser.add_argument("--remaining-engines", nargs="+", choices=ENGINES, required=True)
    parser.add_argument("--reserve-bytes", type=int, default=DEFAULT_RESERVE_BYTES)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
        report = assess_live_capacity(preflight, shutil.disk_usage("/").free, args.remaining_engines, args.reserve_bytes)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"3M capacity guard blocked: {exc}", file=sys.stderr)
        return 2
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["decision"] != "pass":
        print("3M capacity guard blocked: insufficient live root-filesystem free space.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
