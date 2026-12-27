#!/usr/bin/env python3
"""Publish a validated paired-run summary into the static dashboard catalogue."""
from __future__ import annotations
import argparse, json, math
from pathlib import Path

ENGINES = ("mysql", "postgresql")
WORKLOADS = ("select", "join", "count", "sum", "insert", "update")


def publish(summary_path: Path, manifest_path: Path, run_url: str, artifact_url: str) -> dict:
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    if summary.get("record_type") != "paired_run_summary" or summary.get("result_type") != "empirical_client_observation_summary":
        raise ValueError("Only validated empirical paired-run summaries can be published")
    run_id = str(summary.get("workflow_run_id", ""))
    revision = str(summary.get("source_revision", ""))
    if not run_id.isdigit() or not revision:
        raise ValueError("Missing workflow run ID or source revision")
    if set(summary.get("engines", {})) != set(ENGINES):
        raise ValueError("Expected exactly MySQL and PostgreSQL")
    if set(summary.get("workload_summary", {})) != set(ENGINES):
        raise ValueError("Missing engine workload summaries")
    method = summary.get("method")
    if not isinstance(method, dict):
        raise ValueError("Missing benchmark method metadata")
    sum_mode = method.get("sum_validation_mode")
    expected_sum_cents = method.get("expected_sum_cents")
    if sum_mode not in ("prepared_dataset_oracle", "external_dataset_non_null_only"):
        raise ValueError("Missing or unsupported SUM validation mode")
    if sum_mode == "prepared_dataset_oracle" and (not isinstance(expected_sum_cents, int) or isinstance(expected_sum_cents, bool) or expected_sum_cents < 0):
        raise ValueError("Prepared SUM oracle must be a non-negative integer number of cents")
    if sum_mode == "external_dataset_non_null_only" and expected_sum_cents is not None:
        raise ValueError("External SUM validation must not claim a preparation oracle")
    profile = summary.get("runner_profile")
    if not isinstance(profile, dict) or profile.get("provider") != "GitHub-hosted Actions runner":
        raise ValueError("Missing normalized runner profile")
    for key in ("os", "architecture", "runner_image_os", "runner_image_version"):
        if not isinstance(profile.get(key), str) or not profile[key].strip():
            raise ValueError(f"Invalid runner profile {key}")
    for key in ("logical_cpu_count", "host_memory_mib", "workspace_filesystem_total_bytes", "root_filesystem_total_bytes"):
        if not isinstance(profile.get(key), int) or isinstance(profile.get(key), bool) or profile[key] <= 0:
            raise ValueError(f"Invalid runner profile {key}")
    limits = profile.get("container_limits")
    if not isinstance(limits, dict) or not isinstance(limits.get("cpu_limit_cores"), (int, float)) or limits["cpu_limit_cores"] <= 0 or not isinstance(limits.get("memory_limit_bytes"), int) or limits["memory_limit_bytes"] <= 0:
        raise ValueError("Invalid runner profile container limits")
    for engine in ENGINES:
        if set(summary["workload_summary"][engine]) != set(WORKLOADS):
            raise ValueError(f"Incomplete workload summary for {engine}")
        for workload in WORKLOADS:
            validation = summary["workload_summary"][engine][workload].get("result_validation")
            if not isinstance(validation, list) or len(validation) != 3 or any(not isinstance(item, dict) or item.get("passed") is not True or item.get("repetition") != index for index, item in enumerate(validation, 1)):
                raise ValueError(f"Missing or failed per-repetition result validation for {engine}/{workload}")
            if workload == "sum":
                if sum_mode == "prepared_dataset_oracle":
                    if any(item.get("sum_non_null") is not True or item.get("sum_cents") != expected_sum_cents or item.get("expected_sum_match") is not True for item in validation):
                        raise ValueError(f"Prepared SUM oracle evidence is missing or inconsistent for {engine}")
                elif any(item.get("sum_non_null") is not True or "sum_cents" in item or "expected_sum_match" in item for item in validation):
                    raise ValueError(f"External SUM evidence overstates preparation validation for {engine}")
            value = summary["workload_summary"][engine][workload].get("mean_ms")
            if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
                raise ValueError(f"Invalid mean for {engine}/{workload}")
        memory = summary["engines"][engine].get("batch_memory", {})
        if memory.get("metric") != "peak_database_container_memory_bytes" or not isinstance(memory.get("peak_usage_bytes"), int) or memory["peak_usage_bytes"] <= 0:
            raise ValueError(f"Missing batch memory observation for {engine}")
        sample_count = memory.get("sample_count")
        interval = memory.get("sample_interval_seconds")
        quality = memory.get("sampling_quality")
        if not isinstance(sample_count, int) or isinstance(sample_count, bool) or sample_count < 2:
            raise ValueError(f"Invalid batch memory sample count for {engine}")
        if not isinstance(interval, (int, float)) or isinstance(interval, bool) or not math.isfinite(interval) or interval < 0.5:
            raise ValueError(f"Invalid requested memory sample interval for {engine}")
        if not isinstance(quality, dict) or quality.get("requested_interval_seconds") != interval:
            raise ValueError(f"Missing or inconsistent memory sampling quality for {engine}")
        quality_sample_count = quality.get("sample_count")
        if not isinstance(quality_sample_count, int) or isinstance(quality_sample_count, bool) or quality_sample_count != sample_count:
            raise ValueError(f"Memory sample count disagrees with sampling-quality evidence for {engine}")
        gap_values = [quality.get("observed_span_seconds"), quality.get("minimum_observed_gap_seconds"), quality.get("maximum_observed_gap_seconds")]
        if any(not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0 for value in gap_values):
            raise ValueError(f"Invalid observed memory sample cadence for {engine}")
        if quality["maximum_observed_gap_seconds"] < quality["minimum_observed_gap_seconds"] or quality["observed_span_seconds"] < quality["maximum_observed_gap_seconds"]:
            raise ValueError(f"Inconsistent observed memory sample cadence for {engine}")
        rounding_tolerance = (sample_count + 1) * 0.001
        minimum_span = (sample_count - 1) * quality["minimum_observed_gap_seconds"]
        maximum_span = (sample_count - 1) * quality["maximum_observed_gap_seconds"]
        if quality["observed_span_seconds"] + rounding_tolerance < minimum_span or quality["observed_span_seconds"] - rounding_tolerance > maximum_span:
            raise ValueError(f"Memory sample count and cadence cannot describe the same observation sequence for {engine}")
        memory_limit = memory.get("container_memory_limit_bytes")
        if not isinstance(memory_limit, int) or isinstance(memory_limit, bool) or memory_limit <= 0:
            raise ValueError(f"Invalid database-container memory limit for {engine}")
        if memory_limit != limits["memory_limit_bytes"]:
            raise ValueError(f"Batch memory limit disagrees with the normalized runner profile for {engine}")
        if memory["peak_usage_bytes"] > memory_limit:
            raise ValueError(f"Observed batch memory exceeds the database-container limit for {engine}")
        memory_scope = memory.get("scope")
        memory_source = memory.get("source")
        if not isinstance(memory_scope, str) or "entire engine benchmark batch" not in memory_scope or "not attributable to an individual SQL statement" not in memory_scope:
            raise ValueError(f"Batch memory scope is missing or overstated for {engine}")
        if not isinstance(memory_source, str) or "docker stats" not in memory_source or "subtracts cache" not in memory_source:
            raise ValueError(f"Batch memory source or cache definition is missing for {engine}")
        if memory.get("peak_definition") != "maximum observed Docker stats sample; transient peaks between samples may be missed":
            raise ValueError(f"Memory peak definition is missing or overstated for {engine}")
        disk = summary["engines"][engine].get("host_disk_observation")
        if not isinstance(disk, dict) or disk.get("metric") != "host_root_filesystem_free_bytes":
            raise ValueError(f"Missing host disk observation for {engine}")
        total = disk.get("total_bytes_at_start")
        start_free = disk.get("free_bytes_at_start")
        minimum_free = disk.get("minimum_free_bytes_observed")
        end_free = disk.get("free_bytes_at_end")
        values = (total, start_free, minimum_free, end_free)
        if any(not isinstance(value, int) or isinstance(value, bool) for value in values):
            raise ValueError(f"Invalid host disk byte observation for {engine}")
        if total <= 0 or any(value < 0 or value > total for value in values[1:]) or minimum_free > min(start_free, end_free):
            raise ValueError(f"Host disk observation is outside filesystem capacity for {engine}")
        if profile["root_filesystem_total_bytes"] != total:
            raise ValueError(f"Runner profile root filesystem total disagrees with host disk observation for {engine}")
        if not isinstance(disk.get("sample_count"), int) or disk["sample_count"] < 2:
            raise ValueError(f"Invalid host disk sample count for {engine}")
        if "runner root filesystem" not in str(disk.get("scope", "")) or not isinstance(disk.get("sample_interval_seconds"), (int, float)) or isinstance(disk.get("sample_interval_seconds"), bool) or disk["sample_interval_seconds"] < 0.5:
            raise ValueError(f"Invalid host disk scope or sample interval for {engine}")
        storage = summary["engines"][engine].get("database_storage_observation")
        if not isinstance(storage, dict) or storage.get("metric") != "database_data_volume_bytes" or storage.get("engine") != engine:
            raise ValueError(f"Missing database-specific storage observation for {engine}")
        expected_directory = "/var/lib/postgresql/data" if engine == "postgresql" else "/var/lib/mysql"
        if storage.get("data_directory") != expected_directory or storage.get("mount_type") != "volume":
            raise ValueError(f"Unexpected database data mount for {engine}")
        for key in ("volume_bytes_at_start", "volume_bytes_at_end", "volume_growth_bytes",
                    "container_writable_layer_bytes_at_start", "container_writable_layer_bytes_at_end",
                    "container_writable_layer_growth_bytes"):
            if not isinstance(storage.get(key), int) or isinstance(storage.get(key), bool):
                raise ValueError(f"Invalid database storage byte observation for {engine}")
        if storage["volume_growth_bytes"] != storage["volume_bytes_at_end"] - storage["volume_bytes_at_start"]:
            raise ValueError(f"Inconsistent database volume growth for {engine}")
        if storage["container_writable_layer_growth_bytes"] != storage["container_writable_layer_bytes_at_end"] - storage["container_writable_layer_bytes_at_start"]:
            raise ValueError(f"Inconsistent writable-layer growth for {engine}")
        if storage.get("sampling_method") != "two boundary snapshots only; not a peak or time-series measurement":
            raise ValueError(f"Unclear database storage measurement boundary for {engine}")
    manifest = {"schema_version": 1, "result_type": "empirical_client_observation_catalogue", "runs": []}
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("schema_version") != 1 or not isinstance(manifest.get("runs"), list):
            raise ValueError("Unsupported or malformed results catalogue")
    existing = next((item for item in manifest["runs"] if str(item.get("workflow_run_id")) == run_id), None)
    if existing is not None:
        # A retry after a successful push may see the same run already present.
        # Treat an exact replay as idempotent; reject any conflicting payload.
        comparable = {
            "workflow_run_id": run_id,
            "source_revision": revision,
            "runner_profile": profile,
            "scale_rows": summary.get("scale_rows"),
            "method": summary.get("method"),
            "engines": summary["engines"],
            "workload_summary": summary["workload_summary"],
            "result_validation_contract": summary.get("result_validation_contract"),
            "paired_descriptive_comparison": summary.get("paired_descriptive_comparison", []),
        }
        existing_comparable = {key: existing.get(key) for key in comparable}
        if existing_comparable == comparable:
            return manifest
        raise ValueError(f"Workflow run {run_id} already exists with conflicting data")
    record = {
        "workflow_run_id": run_id,
        "workflow_run_number": summary.get("workflow_run_number"),
        "source_revision": revision,
        "runner_profile": profile,
        "scale_rows": summary.get("scale_rows"),
        "run_url": run_url,
        "artifact_url": artifact_url,
        "claim_boundary": summary.get("claim_boundary"),
        "method": summary.get("method"),
        "engines": summary["engines"],
        "workload_summary": summary["workload_summary"],
        "result_validation_contract": summary.get("result_validation_contract"),
        "paired_descriptive_comparison": summary.get("paired_descriptive_comparison", []),
    }
    manifest["runs"] = [record] + manifest["runs"]
    manifest["runs"] = manifest["runs"][:20]
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", default="results/paired-summary.json")
    parser.add_argument("--manifest", default="data/recorded-results.json")
    parser.add_argument("--run-url", required=True)
    parser.add_argument("--artifact-url", required=True)
    args = parser.parse_args()
    manifest = publish(Path(args.summary), Path(args.manifest), args.run_url, args.artifact_url)
    print(f"Published workflow run {manifest['runs'][0]['workflow_run_id']}; catalogue contains {len(manifest['runs'])} run(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
