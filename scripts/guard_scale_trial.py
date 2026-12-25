#!/usr/bin/env python3
"""Fail-closed live disk guard for a manually reviewed 3M paired trial."""
from __future__ import annotations
import argparse, json, shutil, sys
from pathlib import Path

ENGINES = ("postgresql", "mysql")
BASE_SCALE = 1_000_000
TARGET_SCALE = 3_000_000
DEFAULT_RESERVE_BYTES = 4_200_000_000

def assess_live_capacity(preflight: dict, free_bytes: int, remaining_engines: list[str], reserve_bytes: int = DEFAULT_RESERVE_BYTES) -> dict:
    if preflight.get("record_type") != "scale_feasibility_preflight":
        raise ValueError("Preflight report type is invalid.")
    if preflight.get("target_scale_rows") != TARGET_SCALE:
        raise ValueError("Only the reviewed 3M preflight can guard this trial.")
    if preflight.get("decision") != "eligible_for_manual_trial_review" or preflight.get("blockers") != []:
        raise ValueError("Scale preflight is blocked or contains blockers.")
    required, observed = preflight.get("required_independent_storage_sessions"), preflight.get("independent_storage_sessions")
    if not isinstance(required, int) or isinstance(required, bool) or not isinstance(observed, int) or isinstance(observed, bool) or observed < required or required < 3:
        raise ValueError("At least three independent storage-observed sessions are required.")
    if not isinstance(free_bytes, int) or isinstance(free_bytes, bool) or free_bytes < 0:
        raise ValueError("Live free-space observation is invalid.")
    if not isinstance(reserve_bytes, int) or isinstance(reserve_bytes, bool) or reserve_bytes < 1:
        raise ValueError("Safety reserve must be a positive integer.")
    if not remaining_engines or len(set(remaining_engines)) != len(remaining_engines) or any(e not in ENGINES for e in remaining_engines):
        raise ValueError("Remaining engines must be a non-empty unique subset of PostgreSQL and MySQL.")
    growth = preflight.get("worst_observed_1m_volume_growth_bytes")
    if not isinstance(growth, dict):
        raise ValueError("Preflight lacks per-engine storage growth evidence.")
    projected = 0
    for engine in remaining_engines:
        value = growth.get(engine)
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError(f"Invalid projected growth evidence for {engine}.")
        projected += value * (TARGET_SCALE // BASE_SCALE - 1)
    required_free = projected + reserve_bytes
    return {
        "record_type": "live_scale_capacity_guard",
        "result_type": "live_host_free_space_check_not_capacity_guarantee",
        "target_scale_rows": TARGET_SCALE,
        "remaining_engines": remaining_engines,
        "projected_additional_database_volume_bytes": projected,
        "safety_reserve_bytes": reserve_bytes,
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
