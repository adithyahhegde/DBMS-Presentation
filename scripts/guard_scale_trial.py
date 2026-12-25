#!/usr/bin/env python3
"""Fail-closed live disk guard for a manually requested 3M paired trial."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from pathlib import Path

SUPPORTED_SCALE = 3_000_000
ENGINES = ("mysql", "postgresql")
REQUIRED_RESERVE_BYTES = 4_200_000_000  # 30% of the documented 14 GB free-space floor


def evaluate_guard(preflight: dict, target_scale: int, live_free_bytes: int,
                   reserve_bytes: int = REQUIRED_RESERVE_BYTES,
                   remaining_engines: tuple[str, ...] = ENGINES) -> dict:
    if target_scale != SUPPORTED_SCALE:
        raise ValueError("Only the manually reviewed 3M trial is supported by this guard.")
    if not isinstance(live_free_bytes, int) or isinstance(live_free_bytes, bool) or live_free_bytes < 0:
        raise ValueError("live_free_bytes must be a non-negative integer.")
    if not isinstance(reserve_bytes, int) or isinstance(reserve_bytes, bool) or reserve_bytes <= 0:
        raise ValueError("reserve_bytes must be a positive integer.")
    if not isinstance(preflight, dict) or preflight.get("record_type") != "scale_feasibility_preflight":
        raise ValueError("A valid scale-feasibility preflight report is required.")
    if preflight.get("target_scale_rows") != target_scale:
        raise ValueError("Preflight target scale does not match the requested trial.")
    if preflight.get("decision") != "eligible_for_manual_trial_review":
        raise ValueError("Evidence preflight is not eligible for manual trial review.")
    if preflight.get("blockers") not in ([], None):
        raise ValueError("Evidence preflight contains blockers.")
    sessions = preflight.get("independent_storage_sessions")
    required = preflight.get("required_independent_storage_sessions")
    if (not isinstance(sessions, int) or isinstance(sessions, bool) or not isinstance(required, int)
            or isinstance(required, bool) or sessions < required or required < 3):
        raise ValueError("Preflight does not contain the required independent storage evidence.")
    if not remaining_engines or len(set(remaining_engines)) != len(remaining_engines) or any(engine not in ENGINES for engine in remaining_engines):
        raise ValueError("remaining_engines must contain unique supported engines.")
    if set(remaining_engines) == set(ENGINES):
        projection = (preflight.get("screening_projection") or {}).get("projected_additional_combined_volume_bytes")
    else:
        growth = preflight.get("worst_observed_1m_volume_growth_bytes")
        if not isinstance(growth, dict):
            raise ValueError("Per-engine storage growth is required for a remaining-engine recheck.")
        base_scale = preflight.get("base_scale_rows")
        if not isinstance(base_scale, int) or isinstance(base_scale, bool) or base_scale <= 0:
            raise ValueError("Preflight base scale is missing or invalid.")
        factor = target_scale / base_scale
        if not math.isfinite(factor) or factor <= 1:
            raise ValueError("Preflight base scale is missing or invalid.")
        values = []
        for engine in remaining_engines:
            value = growth.get(engine)
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
                raise ValueError("Per-engine projected storage growth is missing or invalid.")
            values.append(value * (factor - 1))
        projection = sum(values)
    if not isinstance(projection, (int, float)) or isinstance(projection, bool) or not math.isfinite(projection) or projection < 0:
        raise ValueError("Preflight projected storage requirement is missing or invalid.")
    projected_bytes = math.ceil(projection)
    required_free_bytes = projected_bytes + reserve_bytes
    passed = live_free_bytes >= required_free_bytes
    return {
        "record_type": "live_scale_trial_guard",
        "result_type": "live_host_free_space_check_not_a_capacity_guarantee",
        "target_scale_rows": target_scale,
        "preflight_decision": preflight["decision"],
        "independent_storage_sessions": sessions,
        "projected_additional_volume_bytes_for_remaining_engines": projected_bytes,
        "remaining_engines": list(remaining_engines),
        "required_reserve_bytes": reserve_bytes,
        "required_live_free_bytes": required_free_bytes,
        "live_root_filesystem_free_bytes": live_free_bytes,
        "decision": "guard_passed_manual_confirmation_already_required" if passed else "blocked_insufficient_live_free_space",
        "claim_boundary": "A passing live guard is a point-in-time disk check, not a capacity guarantee. It does not authorize 5M or guarantee successful completion."
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--remaining-engines", nargs="+", choices=ENGINES, default=list(ENGINES))
    args = parser.parse_args()
    try:
        preflight = json.loads(args.preflight.read_text(encoding="utf-8"))
        live_free = shutil.disk_usage("/").free
        report = evaluate_guard(preflight, SUPPORTED_SCALE, live_free, remaining_engines=tuple(args.remaining_engines))
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        return 0 if report["decision"] == "guard_passed_manual_confirmation_already_required" else 1
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print("Scale trial guard failed closed: " + str(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
