#!/usr/bin/env python3
"""Conservative, non-authorizing storage preflight for a larger DB benchmark scale."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

BASE_SCALE = 1_000_000
ENGINES = ("mysql", "postgresql")
STORAGE_METHOD = "two boundary snapshots only; not a peak or time-series measurement"
STORAGE_BOUNDARY = "immediately before data preparation and immediately after all benchmark workloads"
# Preserve raw host-memory readings while tolerating small VM metadata fluctuations.
HOST_MEMORY_PROFILE_TOLERANCE_MIB = 16
EXPECTED_DIRECTORIES = {
    "mysql": "/var/lib/mysql",
    "postgresql": "/var/lib/postgresql/data",
}


def _valid_nonnegative_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _valid_storage(storage: object, engine: str) -> bool:
    if not isinstance(storage, dict):
        return False
    if storage.get("metric") != "database_data_volume_bytes" or storage.get("engine") != engine:
        return False
    if storage.get("data_directory") != EXPECTED_DIRECTORIES[engine]:
        return False
    if storage.get("mount_type") not in ("volume", "bind"):
        return False
    if storage.get("sampling_method") != STORAGE_METHOD:
        return False
    if storage.get("measurement_boundary") != STORAGE_BOUNDARY:
        return False
    source = storage.get("source")
    if not isinstance(source, str) or "du -sb" not in source or "Docker SizeRw" not in source:
        return False
    fields = (
        "volume_bytes_at_start", "volume_bytes_at_end",
        "container_writable_layer_bytes_at_start",
        "container_writable_layer_bytes_at_end",
        "container_writable_layer_growth_bytes",
    )
    if any(not _valid_nonnegative_int(storage.get(key)) for key in fields):
        return False
    expected_volume_growth = storage["volume_bytes_at_end"] - storage["volume_bytes_at_start"]
    expected_layer_growth = (
        storage["container_writable_layer_bytes_at_end"]
        - storage["container_writable_layer_bytes_at_start"]
    )
    return (
        isinstance(storage.get("volume_growth_bytes"), int)
        and not isinstance(storage.get("volume_growth_bytes"), bool)
        and storage["volume_growth_bytes"] == expected_volume_growth
        and storage["container_writable_layer_growth_bytes"] == expected_layer_growth
    )


def _valid_host_disk(disk: object) -> bool:
    if not isinstance(disk, dict):
        return False
    if disk.get("metric") != "host_root_filesystem_free_bytes":
        return False
    scope = disk.get("scope")
    if not isinstance(scope, str) or "runner root filesystem" not in scope or "not attributable" not in scope:
        return False
    count = disk.get("sample_count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 2:
        return False
    interval = disk.get("sample_interval_seconds")
    if not isinstance(interval, (int, float)) or isinstance(interval, bool) or not math.isfinite(interval) or interval < 0.5:
        return False
    fields = ("total_bytes_at_start", "free_bytes_at_start", "minimum_free_bytes_observed", "free_bytes_at_end")
    if any(not _valid_nonnegative_int(disk.get(key)) for key in fields):
        return False
    total = disk["total_bytes_at_start"]
    if total <= 0 or any(disk[key] > total for key in fields[1:]):
        return False
    return disk["minimum_free_bytes_observed"] <= min(
        disk["free_bytes_at_start"], disk["free_bytes_at_end"]
    )


def _valid_runner_profile(profile: object) -> bool:
    if not isinstance(profile, dict) or profile.get("provider") != "GitHub-hosted Actions runner":
        return False
    for key in ("os", "architecture", "runner_image_os", "runner_image_version"):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            return False
    for key in ("logical_cpu_count", "host_memory_mib", "workspace_filesystem_total_bytes", "root_filesystem_total_bytes"):
        if not _valid_nonnegative_int(profile.get(key)) or profile[key] <= 0:
            return False
    limits = profile.get("container_limits")
    if not isinstance(limits, dict):
        return False
    cpu, memory = limits.get("cpu_limit_cores"), limits.get("memory_limit_bytes")
    if not isinstance(cpu, (int, float)) or isinstance(cpu, bool) or not math.isfinite(cpu) or cpu <= 0:
        return False
    return _valid_nonnegative_int(memory) and memory > 0


def assess_catalogue(
    catalogue: dict,
    target_scale: int,
    minimum_sessions: int = 3,
    documented_runner_free_space_gb: float = 14.0,
    safety_reserve_fraction: float = 0.30,
) -> dict:
    if target_scale not in (3_000_000, 5_000_000):
        raise ValueError("target_scale must be 3,000,000 or 5,000,000")
    if not isinstance(minimum_sessions, int) or isinstance(minimum_sessions, bool) or minimum_sessions < 2:
        raise ValueError("minimum_sessions must be an integer of at least 2")
    if not math.isfinite(documented_runner_free_space_gb) or documented_runner_free_space_gb <= 0:
        raise ValueError("documented_runner_free_space_gb must be positive")
    if not math.isfinite(safety_reserve_fraction) or not 0 < safety_reserve_fraction < 1:
        raise ValueError("safety_reserve_fraction must be between 0 and 1")

    runs = catalogue.get("runs")
    if not isinstance(runs, list):
        raise ValueError("catalogue.runs must be an array")

    # A duplicate workflow ID invalidates every occurrence: never let ordering
    # decide which duplicate is treated as an independent experiment.
    id_counts: dict[str, int] = {}
    for run in runs:
        if isinstance(run, dict) and run.get("scale_rows") == BASE_SCALE:
            run_id = str(run.get("workflow_run_id", "")).strip()
            if run_id:
                id_counts[run_id] = id_counts.get(run_id, 0) + 1
    duplicate_ids = sorted(run_id for run_id, count in id_counts.items() if count > 1)

    candidates = []
    for run in runs:
        if not isinstance(run, dict) or run.get("scale_rows") != BASE_SCALE:
            continue
        run_id = str(run.get("workflow_run_id", "")).strip()
        if not run_id or id_counts.get(run_id) != 1:
            continue
        source_revision = run.get("source_revision")
        if not isinstance(source_revision, str) or len(source_revision) != 40:
            continue
        engines = run.get("engines")
        method = run.get("method")
        runner_profile = run.get("runner_profile")
        if not isinstance(engines, dict) or not isinstance(method, dict) or not _valid_runner_profile(runner_profile):
            continue
        if method.get("repetitions") != 3 or method.get("warmups") != 1:
            continue
        if not all(isinstance(method.get(key), str) and method[key].strip() for key in ("schema", "timing_boundary")):
            continue

        observations = {}
        host_totals = set()
        complete = True
        for engine in ENGINES:
            engine_record = engines.get(engine)
            if not isinstance(engine_record, dict):
                complete = False
                break
            version = engine_record.get("version")
            storage = engine_record.get("database_storage_observation")
            disk = engine_record.get("host_disk_observation")
            if not isinstance(version, str) or not version.strip():
                complete = False
                break
            if not _valid_storage(storage, engine) or not _valid_host_disk(disk):
                complete = False
                break
            if runner_profile["root_filesystem_total_bytes"] != disk["total_bytes_at_start"]:
                complete = False
                break
            host_totals.add(disk["total_bytes_at_start"])
            observations[engine] = {
                "version": version,
                "growth_bytes": storage["volume_growth_bytes"],
                "end_bytes": storage["volume_bytes_at_end"],
                "writable_layer_growth_bytes": storage["container_writable_layer_growth_bytes"],
                "host_total_bytes": disk["total_bytes_at_start"],
                "host_minimum_free_bytes": disk["minimum_free_bytes_observed"],
            }
        if complete and len(host_totals) == 1:
            candidates.append({
                "workflow_run_id": run_id,
                "source_revision": source_revision,
                "runner_profile": runner_profile,
                "method": {key: method[key] for key in ("schema", "timing_boundary", "repetitions", "warmups")},
                "engines": observations,
            })

    blockers = []
    if duplicate_ids:
        blockers.append("Duplicate workflow run IDs exist in the 1M catalogue; all occurrences of those IDs were excluded.")
    if len(candidates) < minimum_sessions:
        blockers.append(
            f"Only {len(candidates)} independent 1M sessions have complete, internally consistent database-volume and host-disk observations; {minimum_sessions} are required."
        )

    method_signatures = {
        (item["method"]["schema"], item["method"]["timing_boundary"],
         item["method"]["repetitions"], item["method"]["warmups"])
        for item in candidates
    }
    if len(method_signatures) > 1:
        blockers.append("Storage-observed sessions use different schema, timing-boundary or repetition/warm-up methods.")
    runner_profile_signatures = set()
    host_memory_values = []
    for item in candidates:
        normalized_profile = dict(item["runner_profile"])
        normalized_profile.pop("host_memory_mib", None)
        normalized_limits = dict(normalized_profile["container_limits"])
        normalized_limits["cpu_limit_cores"] = float(normalized_limits["cpu_limit_cores"])
        normalized_profile["container_limits"] = normalized_limits
        runner_profile_signatures.add(json.dumps(normalized_profile, sort_keys=True, separators=(",", ":")))
        host_memory_values.append(item["runner_profile"]["host_memory_mib"])
    host_memory_range = [min(host_memory_values), max(host_memory_values)] if host_memory_values else None
    if len(runner_profile_signatures) > 1:
        blockers.append("Storage-observed sessions use different runner image, OS, architecture, logical CPUs, workspace capacity or database-container limits.")
    if host_memory_values and max(host_memory_values) - min(host_memory_values) > HOST_MEMORY_PROFILE_TOLERANCE_MIB:
        blockers.append(
            f"Storage-observed sessions report host memory values differing by more than the {HOST_MEMORY_PROFILE_TOLERANCE_MIB} MiB profile tolerance."
        )

    versions = {}
    growth = {}
    writable_growth = {}
    for engine in ENGINES:
        values = [item["engines"][engine] for item in candidates]
        versions[engine] = sorted({item["version"] for item in values})
        if len(versions[engine]) != 1:
            blockers.append(f"{engine}: exact engine version is missing or differs across storage-observed sessions.")
        if any(item["growth_bytes"] < 0 for item in values):
            blockers.append(f"{engine}: negative data-volume growth prevents a conservative projection.")
        growth[engine] = max((item["growth_bytes"] for item in values), default=None)
        writable_growth[engine] = max((item["writable_layer_growth_bytes"] for item in values), default=None)

    totals = [item["engines"][engine]["host_total_bytes"] for item in candidates for engine in ENGINES]
    min_free = [item["engines"][engine]["host_minimum_free_bytes"] for item in candidates for engine in ENGINES]
    documented_free_bytes = int(documented_runner_free_space_gb * 1_000_000_000)
    observed_total_range = [min(totals), max(totals)] if totals else None

    ratio = target_scale / BASE_SCALE
    projected_extra = None
    conservative_minimum_free = min(min_free) if min_free else None
    # Treat the documented 14 GB as a conservative free-space guarantee, not
    # as the total size of the root filesystem. Actual VM disk totals may vary.
    conservative_free_basis = (
        min(documented_free_bytes, conservative_minimum_free)
        if conservative_minimum_free is not None else None
    )
    reserve_bytes = int(documented_free_bytes * safety_reserve_fraction)
    if all(growth[engine] is not None for engine in ENGINES):
        projected_extra = sum(growth[engine] * (ratio - 1) for engine in ENGINES)
    if projected_extra is not None and conservative_free_basis is not None:
        usable_headroom = max(0, conservative_free_basis - reserve_bytes)
        if projected_extra > usable_headroom:
            blockers.append("Linear screening projection exceeds the conservative free-space basis after the configured safety reserve.")

    return {
        "record_type": "scale_feasibility_preflight",
        "result_type": "empirical_storage_evidence_screening_not_a_capacity_guarantee",
        "target_scale_rows": target_scale,
        "base_scale_rows": BASE_SCALE,
        "independent_storage_sessions": len(candidates),
        "required_independent_storage_sessions": minimum_sessions,
        "excluded_duplicate_workflow_ids": duplicate_ids,
        "workflow_run_ids": [item["workflow_run_id"] for item in candidates],
        "source_revisions": [item["source_revision"] for item in candidates],
        "engine_versions": versions,
        "method_signatures": [list(signature) for signature in sorted(method_signatures)],
        "comparable_runner_profile_count": len(runner_profile_signatures),
        "host_memory_mib_range": host_memory_range,
        "host_memory_profile_tolerance_mib": HOST_MEMORY_PROFILE_TOLERANCE_MIB,
        "runner_profile": candidates[0]["runner_profile"] if candidates and len(runner_profile_signatures) == 1 and (not host_memory_values or max(host_memory_values) - min(host_memory_values) <= HOST_MEMORY_PROFILE_TOLERANCE_MIB) else None,
        "worst_observed_1m_volume_growth_bytes": growth,
        "worst_observed_1m_writable_layer_growth_bytes": writable_growth,
        "screening_projection": {
            "method": "worst observed 1M data-volume growth per engine multiplied by the additional scale factor; screening only, not a measured larger-scale result",
            "projected_additional_combined_volume_bytes": projected_extra,
            "observed_minimum_host_free_bytes_across_sessions": conservative_minimum_free,
            "documented_runner_free_space_guarantee_bytes": documented_free_bytes,
            "conservative_free_space_basis_bytes": conservative_free_basis,
            "observed_root_filesystem_total_range_bytes": observed_total_range,
            "safety_reserve_fraction": safety_reserve_fraction,
            "safety_reserve_bytes": reserve_bytes,
        },
        "decision": "eligible_for_manual_trial_review" if not blockers else "blocked",
        "blockers": blockers,
        "claim_boundary": "This preflight never starts a benchmark and never authorizes a scale automatically. A passing screen only permits a separately reviewed, guarded trial. Boundary storage snapshots are not peak storage measurements; linear scaling is an assumption to screen feasibility, not a result.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogue", type=Path, default=Path("data/recorded-results.json"))
    parser.add_argument("--target-scale", type=int, choices=(3_000_000, 5_000_000), required=True)
    parser.add_argument("--minimum-sessions", type=int, default=3)
    parser.add_argument("--documented-runner-free-space-gb", type=float, default=14.0)
    parser.add_argument("--safety-reserve-fraction", type=float, default=0.30)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        catalogue = json.loads(args.catalogue.read_text(encoding="utf-8"))
        report = assess_catalogue(
            catalogue, args.target_scale, args.minimum_sessions,
            args.documented_runner_free_space_gb, args.safety_reserve_fraction,
        )
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        print(f"Preflight failed: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
