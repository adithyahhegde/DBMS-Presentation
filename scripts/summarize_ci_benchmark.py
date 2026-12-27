#!/usr/bin/env python3
"""Validate and summarize one paired PostgreSQL/MySQL CI benchmark artifact."""
from __future__ import annotations
import argparse, csv, json, math, statistics
from pathlib import Path

EXPECTED_WORKLOADS = ("select", "join", "count", "sum", "insert", "update")
EXPECTED_ENGINES = ("mysql", "postgresql")
EXPECTED_REPETITIONS = 3
REQUIRED_3M_GUARD_RESERVE_BYTES = 4_200_000_000


def read_json(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read valid JSON from {path.name}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object")
    return value


def normalize_runner_profile(hosted_runner: object, root_filesystem_total_bytes: object) -> dict:
    """Normalize stable runner identity; exclude changing free-space samples."""
    if not isinstance(hosted_runner, dict):
        raise ValueError("Runner environment metadata is required")
    strings = ("provider", "os", "architecture", "runner_image_os", "runner_image_version")
    if any(not isinstance(hosted_runner.get(key), str) or not hosted_runner[key].strip() for key in strings):
        raise ValueError("Runner environment identity is incomplete")
    integers = ("logical_cpu_count", "host_memory_total_bytes", "workspace_filesystem_total_bytes")
    if any(not isinstance(hosted_runner.get(key), int) or isinstance(hosted_runner.get(key), bool) or hosted_runner[key] <= 0 for key in integers):
        raise ValueError("Runner environment resource metadata is invalid")
    if not isinstance(root_filesystem_total_bytes, int) or isinstance(root_filesystem_total_bytes, bool) or root_filesystem_total_bytes <= 0:
        raise ValueError("Runner root filesystem capacity is invalid")
    limits = hosted_runner.get("container_limits")
    if not isinstance(limits, dict) or not isinstance(limits.get("cpu_limit_cores"), (int, float)) or limits["cpu_limit_cores"] <= 0 or not isinstance(limits.get("memory_limit_bytes"), int) or limits["memory_limit_bytes"] <= 0:
        raise ValueError("Runner database-container limits are invalid")
    return {
        "provider": hosted_runner["provider"],
        "os": hosted_runner["os"],
        "architecture": hosted_runner["architecture"],
        "logical_cpu_count": hosted_runner["logical_cpu_count"],
        "host_memory_mib": round(hosted_runner["host_memory_total_bytes"] / (1024 * 1024)),
        "runner_image_os": hosted_runner["runner_image_os"],
        "runner_image_version": hosted_runner["runner_image_version"],
        "workspace_filesystem_total_bytes": hosted_runner["workspace_filesystem_total_bytes"],
        "root_filesystem_total_bytes": root_filesystem_total_bytes,
        "container_limits": {
            "cpu_limit_cores": float(limits["cpu_limit_cores"]),
            "memory_limit_bytes": limits["memory_limit_bytes"],
        },
    }


def validate_result_validation(row: dict, engine: str, workload: str, repetition: int, expected_rows: int, write_rows: int, expected_sum_cents: int | None = None) -> dict:
    """Require per-repetition correctness evidence for each operation."""
    try:
        evidence = json.loads(row.get("result_validation", ""))
    except (TypeError, json.JSONDecodeError) as exc:
        raise ValueError(f"{engine}/{workload}: result validation is missing or invalid JSON") from exc
    if not isinstance(evidence, dict) or evidence.get("passed") is not True:
        raise ValueError(f"{engine}/{workload}: result validation did not pass")
    evidence_repetition = evidence.get("repetition")
    if not isinstance(evidence_repetition, int) or isinstance(evidence_repetition, bool) or evidence_repetition != repetition:
        raise ValueError(f"{engine}/{workload}: result validation repetition does not match the measurement row")
    if workload in ("select", "join"):
        valid = evidence.get("rows_fetched") == expected_rows and evidence.get("expected_rows_match") is True
    elif workload == "count":
        valid = evidence.get("count_result") == expected_rows and evidence.get("expected_rows_match") is True
    elif workload == "sum":
        if expected_sum_cents is None:
            valid = evidence.get("sum_non_null") is True and "sum_cents" not in evidence and "expected_sum_match" not in evidence
        else:
            valid = (evidence.get("sum_non_null") is True
                     and evidence.get("sum_cents") == expected_sum_cents
                     and evidence.get("expected_sum_match") is True)
    else:
        valid = evidence.get("verified_write_rows") == write_rows
    if not valid:
        raise ValueError(f"{engine}/{workload}: result validation evidence does not match the expected result shape")
    return evidence

def validate_engine(directory: Path, engine: str, scale: int) -> tuple[dict, list[dict], dict]:
    stem = f"{engine}-{scale // 1_000_000}m"
    metadata = read_json(directory / f"{stem}.metadata.json")
    resources = read_json(directory / f"{stem}.resources.json")
    csv_path = directory / f"{stem}.csv"
    try:
        with csv_path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
    except OSError as exc:
        raise ValueError(f"Cannot read {csv_path.name}: {exc}") from exc

    if metadata.get("record_type") != "run_metadata" or metadata.get("result_type") != "empirical_client_observation":
        raise ValueError(f"{engine}: metadata does not identify an empirical client observation")
    if metadata.get("engine") != engine or metadata.get("scale_rows") != scale:
        raise ValueError(f"{engine}: metadata engine or dataset scale mismatch")
    if metadata.get("repetitions") != EXPECTED_REPETITIONS or metadata.get("warmup_repetitions") != 1:
        raise ValueError(f"{engine}: expected one untimed warm-up and three measured repetitions")
    if not metadata.get("engine_version") or not metadata.get("driver_version"):
        raise ValueError(f"{engine}: exact engine and driver versions are required")
    if metadata.get("table_row_counts", {}).get("sales_order") != scale:
        raise ValueError(f"{engine}: sales_order row count does not match requested scale")
    write_rows = metadata.get("write_rows")
    if not isinstance(write_rows, int) or isinstance(write_rows, bool) or write_rows <= 0:
        raise ValueError(f"{engine}: expected write batch size must be a positive integer")
    if metadata.get("table_row_counts", {}).get("write_probe_baseline") != write_rows:
        raise ValueError(f"{engine}: write-probe baseline does not match metadata")
    if not metadata.get("source_revision") or not metadata.get("workflow_run_id"):
        raise ValueError(f"{engine}: source revision and workflow run ID are required")
    normalize_runner_profile(metadata.get("hosted_runner"), metadata.get("host_disk_observation", {}).get("total_bytes_at_start") if isinstance(metadata.get("host_disk_observation"), dict) else None)

    required = {"workload", "repetition", "duration_ms", "record_type", "result_type", "run_id", "engine", "scale_rows", "status", "timing_boundary", "result_validation"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"{engine}: measurement CSV is empty or missing required columns")
    if len(rows) != len(EXPECTED_WORKLOADS) * EXPECTED_REPETITIONS:
        raise ValueError(f"{engine}: expected 18 measurement rows, found {len(rows)}")
    counts = {workload: 0 for workload in EXPECTED_WORKLOADS}
    validation_by_workload = {workload: [] for workload in EXPECTED_WORKLOADS}
    seen = set()
    for row in rows:
        workload = row["workload"]
        if workload not in counts:
            raise ValueError(f"{engine}: unexpected workload {workload!r}")
        try:
            repetition = int(row["repetition"])
            duration = float(row["duration_ms"])
            row_scale = int(row["scale_rows"])
        except (TypeError, ValueError) as exc:
            raise ValueError(f"{engine}: invalid repetition, duration or scale") from exc
        if repetition not in (1, 2, 3) or (workload, repetition) in seen:
            raise ValueError(f"{engine}: duplicate or out-of-range repetition for {workload}")
        if not math.isfinite(duration) or duration <= 0:
            raise ValueError(f"{engine}: duration must be finite and positive")
        if row["record_type"] != "measurement" or row["result_type"] != "empirical_client_observation" or row["status"] != "completed":
            raise ValueError(f"{engine}: non-completed or non-measurement row found")
        if row["run_id"] != metadata.get("run_id") or row["engine"] != engine or row_scale != scale:
            raise ValueError(f"{engine}: measurement provenance does not match metadata")
        if row["timing_boundary"] != metadata.get("timing_boundary"):
            raise ValueError(f"{engine}: timing boundary differs from run metadata")
        expected_sum_cents = metadata.get("expected_sum_cents")
        if expected_sum_cents is not None and (not isinstance(expected_sum_cents, int) or isinstance(expected_sum_cents, bool) or expected_sum_cents < 0):
            raise ValueError(f"{engine}: prepared SUM oracle must be a non-negative integer number of cents")
        expected_sum_mode = "prepared_dataset_oracle" if expected_sum_cents is not None else "external_dataset_non_null_only"
        if metadata.get("sum_validation_mode") != expected_sum_mode:
            raise ValueError(f"{engine}: SUM validation mode does not match the available preparation oracle")
        validation_by_workload[workload].append({"repetition": repetition, **validate_result_validation(row, engine, workload, repetition, scale, write_rows, expected_sum_cents)})
        seen.add((workload, repetition))
        counts[workload] += 1
    if any(count != EXPECTED_REPETITIONS for count in counts.values()):
        raise ValueError(f"{engine}: each workload must have exactly three measured repetitions")

    memory = metadata.get("memory_measurement", {})
    if memory.get("metric") != "peak_database_container_memory_bytes" or not isinstance(memory.get("peak_usage_bytes"), int) or memory["peak_usage_bytes"] <= 0:
        raise ValueError(f"{engine}: valid batch-level Docker memory observation is required")
    if not isinstance(memory.get("sample_count"), int) or memory["sample_count"] < 2:
        raise ValueError(f"{engine}: at least two memory samples are required")
    if memory.get("scope", "").find("entire engine benchmark batch") < 0:
        raise ValueError(f"{engine}: memory scope must identify the entire engine batch")
    if resources.get("engine") != engine or resources.get("scale_rows") != scale:
        raise ValueError(f"{engine}: resource summary engine or scale mismatch")
    if resources.get("metric") != memory["metric"]:
        raise ValueError(f"{engine}: resource summary metric mismatch")
    if resources.get("peak_usage_bytes") != memory["peak_usage_bytes"] or resources.get("sample_count") != memory["sample_count"]:
        raise ValueError(f"{engine}: resource summary does not match run metadata")
    if not isinstance(memory.get("container_memory_limit_bytes"), int) or memory["container_memory_limit_bytes"] <= 0:
        raise ValueError(f"{engine}: valid database-container memory limit is required")
    if memory["peak_usage_bytes"] > memory["container_memory_limit_bytes"]:
        raise ValueError(f"{engine}: reported peak memory exceeds the container limit")
    disk = metadata.get("host_disk_observation")
    if not isinstance(disk, dict) or disk.get("metric") != "host_root_filesystem_free_bytes":
        raise ValueError(f"{engine}: valid host root-filesystem observation is required")
    if "runner root filesystem" not in str(disk.get("scope", "")):
        raise ValueError(f"{engine}: host disk scope must identify the runner root filesystem")
    keys = ("total_bytes_at_start", "free_bytes_at_start", "minimum_free_bytes_observed", "free_bytes_at_end")
    if any(not isinstance(disk.get(key), int) or isinstance(disk.get(key), bool) for key in keys):
        raise ValueError(f"{engine}: host disk byte observations must be integers")
    total, start_free, minimum_free, end_free = (disk[key] for key in keys)
    if total <= 0 or any(value < 0 or value > total for value in (start_free, minimum_free, end_free)):
        raise ValueError(f"{engine}: host disk byte observations are outside filesystem capacity")
    if minimum_free > min(start_free, end_free):
        raise ValueError(f"{engine}: minimum host disk free space exceeds a boundary observation")
    if not isinstance(disk.get("sample_count"), int) or isinstance(disk.get("sample_count"), bool) or disk["sample_count"] < 2:
        raise ValueError(f"{engine}: at least two host disk samples are required")
    if not isinstance(disk.get("sample_interval_seconds"), (int, float)) or isinstance(disk.get("sample_interval_seconds"), bool) or not math.isfinite(disk["sample_interval_seconds"]) or disk["sample_interval_seconds"] < 0.5:
        raise ValueError(f"{engine}: invalid host disk sample interval")
    if resources.get("host_disk_observation") != disk:
        raise ValueError(f"{engine}: resource summary host disk observation does not match run metadata")
    storage = metadata.get("database_storage_observation")
    if not isinstance(storage, dict) or storage.get("metric") != "database_data_volume_bytes" or storage.get("engine") != engine:
        raise ValueError(f"{engine}: valid database-specific storage observation is required")
    if storage.get("data_directory") != ("/var/lib/postgresql/data" if engine == "postgresql" else "/var/lib/mysql"):
        raise ValueError(f"{engine}: database storage data-directory identity mismatch")
    byte_fields = ("volume_bytes_at_start", "volume_bytes_at_end", "volume_growth_bytes",
                   "container_writable_layer_bytes_at_start", "container_writable_layer_bytes_at_end",
                   "container_writable_layer_growth_bytes")
    if any(not isinstance(storage.get(key), int) or isinstance(storage.get(key), bool) for key in byte_fields):
        raise ValueError(f"{engine}: database storage byte observations must be integers")
    if storage["volume_bytes_at_start"] < 0 or storage["volume_bytes_at_end"] < 0 or storage["container_writable_layer_bytes_at_start"] < 0 or storage["container_writable_layer_bytes_at_end"] < 0:
        raise ValueError(f"{engine}: database storage byte observations cannot be negative")
    if storage["volume_growth_bytes"] != storage["volume_bytes_at_end"] - storage["volume_bytes_at_start"]:
        raise ValueError(f"{engine}: database volume growth does not match boundary observations")
    if storage["container_writable_layer_growth_bytes"] != storage["container_writable_layer_bytes_at_end"] - storage["container_writable_layer_bytes_at_start"]:
        raise ValueError(f"{engine}: writable-layer growth does not match boundary observations")
    if storage.get("sampling_method") != "two boundary snapshots only; not a peak or time-series measurement":
        raise ValueError(f"{engine}: database storage measurement boundary is unclear")
    if resources.get("database_storage_observation") != storage:
        raise ValueError(f"{engine}: resource summary database storage observation does not match run metadata")
    resources["result_validation"] = {workload: sorted(items, key=lambda item: item["repetition"]) for workload, items in validation_by_workload.items()}
    return metadata, rows, resources



def validate_3m_guard_evidence(directory: Path, engine_order: list[str], engine_versions: dict, timing_boundary: str) -> dict:
    """Require the eligible preflight and both successful live guard reports."""
    if len(engine_order) != 2 or set(engine_order) != set(EXPECTED_ENGINES):
        raise ValueError("3M engine order must contain MySQL and PostgreSQL exactly once.")
    preflight = read_json(directory / "scale-feasibility-3m.json")
    if preflight.get("record_type") != "scale_feasibility_preflight" or preflight.get("target_scale_rows") != 3_000_000:
        raise ValueError("3M evidence preflight has the wrong record type or target scale.")
    if preflight.get("decision") != "eligible_for_manual_trial_review" or preflight.get("blockers") != []:
        raise ValueError("3M evidence preflight is blocked or contains blockers.")
    required, observed = preflight.get("required_independent_storage_sessions"), preflight.get("independent_storage_sessions")
    if not isinstance(required, int) or isinstance(required, bool) or required < 3 or not isinstance(observed, int) or isinstance(observed, bool) or observed < required:
        raise ValueError("3M preflight has insufficient independent storage sessions.")
    ids = preflight.get("workflow_run_ids")
    if not isinstance(ids, list) or len(ids) != observed or len(set(map(str, ids))) != observed:
        raise ValueError("3M preflight workflow IDs must uniquely identify every counted storage session.")
    if preflight.get("comparable_runner_profile_count") != 1:
        raise ValueError("3M preflight must identify exactly one comparable runner profile.")
    tolerance, memory_range = preflight.get("host_memory_profile_tolerance_mib"), preflight.get("host_memory_mib_range")
    if tolerance != 1 or not isinstance(memory_range, list) or len(memory_range) != 2 or any(not isinstance(v, int) or isinstance(v, bool) for v in memory_range) or memory_range[1] - memory_range[0] > tolerance:
        raise ValueError("3M preflight host-memory profile evidence exceeds the 1 MiB tolerance.")
    versions = preflight.get("engine_versions")
    if not isinstance(versions, dict) or any(versions.get(engine) != [engine_versions.get(engine)] for engine in EXPECTED_ENGINES):
        raise ValueError("3M preflight engine versions do not match the paired benchmark.")
    signatures = preflight.get("method_signatures")
    if not isinstance(signatures, list) or not any(
        isinstance(item, list) and len(item) == 4 and
        item[0] == "simplified customer/sales_order/write_probe" and
        item[1] == timing_boundary and item[2] == EXPECTED_REPETITIONS and item[3] == 1
        for item in signatures
    ):
        raise ValueError("3M preflight methodology does not match the paired benchmark.")
    growth = preflight.get("worst_observed_1m_volume_growth_bytes")
    if not isinstance(growth, dict) or any(not isinstance(growth.get(e), int) or isinstance(growth.get(e), bool) or growth[e] < 0 for e in EXPECTED_ENGINES):
        raise ValueError("3M preflight lacks valid per-engine storage growth evidence.")
    projected_both = sum(growth[e] for e in EXPECTED_ENGINES) * 2
    projection = preflight.get("screening_projection", {}).get("projected_additional_combined_volume_bytes")
    if not isinstance(projection, (int, float)) or isinstance(projection, bool) or not math.isfinite(projection) or projection != projected_both:
        raise ValueError("3M preflight projection does not match the per-engine evidence.")

    def check_guard(filename: str, expected_engines: list[str]) -> dict:
        report = read_json(directory / filename)
        if report.get("record_type") != "live_scale_capacity_guard" or report.get("result_type") != "live_host_free_space_check_not_capacity_guarantee" or report.get("target_scale_rows") != 3_000_000:
            raise ValueError(f"{filename} is not a 3M live capacity guard report.")
        if report.get("decision") != "pass":
            raise ValueError(f"{filename} did not pass.")
        if report.get("remaining_engines") != expected_engines:
            raise ValueError(f"{filename} does not cover the expected remaining engine order.")
        projected = sum(growth[e] for e in expected_engines) * 2
        reserve, required_free, observed_free = (report.get(k) for k in ("safety_reserve_bytes", "required_free_bytes", "observed_live_root_free_bytes"))
        if any(not isinstance(v, int) or isinstance(v, bool) for v in (reserve, required_free, observed_free)):
            raise ValueError(f"{filename} contains invalid byte measurements.")
        if reserve != REQUIRED_3M_GUARD_RESERVE_BYTES or report.get("projected_additional_database_volume_bytes") != projected:
            raise ValueError(f"{filename} projection or safety reserve is inconsistent.")
        if required_free != projected + reserve or observed_free < required_free:
            raise ValueError(f"{filename} free-space arithmetic does not support its pass decision.")
        if "not a capacity guarantee" not in report.get("claim_boundary", ""):
            raise ValueError(f"{filename} must preserve the capacity-guarantee limitation.")
        return report

    first = check_guard("scale-guard-before-first.json", engine_order)
    second = check_guard("scale-guard-before-second.json", [engine_order[1]])
    if first["safety_reserve_bytes"] != second["safety_reserve_bytes"]:
        raise ValueError("The two 3M guards must use the same safety reserve.")
    return {"record_type":"validated_3m_guard_evidence","independent_storage_sessions":observed,"workflow_run_ids":[str(v) for v in ids],"host_memory_mib_range":memory_range,"screening_projection_bytes":projected_both,"first_guard":first,"second_guard":second,"claim_boundary":"Both live disk guards passed; this remains a safeguard, not a capacity guarantee or measured scale result."}


def summarize(directory: Path, scale: int) -> tuple[dict, list[dict]]:
    runs = {engine: validate_engine(directory, engine, scale) for engine in EXPECTED_ENGINES}
    mysql_meta, mysql_rows, _ = runs["mysql"]
    pg_meta, pg_rows, _ = runs["postgresql"]
    shared_fields = ("source_revision", "workflow_run_id", "workflow_run_number", "workflow_run_attempt", "scale_rows", "repetitions", "warmup_repetitions", "write_rows", "expected_sum_cents", "sum_validation_mode", "timing_boundary")
    for field in shared_fields:
        if mysql_meta.get(field) != pg_meta.get(field):
            raise ValueError(f"Paired runs disagree on {field}")
    if mysql_meta.get("workloads") != list(EXPECTED_WORKLOADS) or pg_meta.get("workloads") != list(EXPECTED_WORKLOADS):
        raise ValueError("Paired runs do not declare the six agreed workload statements")
    if mysql_meta.get("engine_order") != pg_meta.get("engine_order"):
        raise ValueError("Paired runs disagree on engine order")
    mysql_runner_profile = normalize_runner_profile(mysql_meta.get("hosted_runner"), mysql_meta["host_disk_observation"]["total_bytes_at_start"])
    pg_runner_profile = normalize_runner_profile(pg_meta.get("hosted_runner"), pg_meta["host_disk_observation"]["total_bytes_at_start"])
    if mysql_runner_profile != pg_runner_profile:
        raise ValueError("Paired runs disagree on stable runner environment profile")
    if mysql_meta.get("run_id") == pg_meta.get("run_id"):
        raise ValueError("Each engine must have a distinct run ID")

    guard_evidence = None
    if scale == 3_000_000:
        guard_evidence = validate_3m_guard_evidence(directory, mysql_meta.get("engine_order", "").split(","), {e: runs[e][0]["engine_version"] for e in EXPECTED_ENGINES}, mysql_meta["timing_boundary"])
    measurements = {"mysql": mysql_rows, "postgresql": pg_rows}
    detail_rows = []
    by_engine = {}
    for engine in EXPECTED_ENGINES:
        by_engine[engine] = {}
        for workload in EXPECTED_WORKLOADS:
            values = [float(row["duration_ms"]) for row in measurements[engine] if row["workload"] == workload]
            mean = statistics.mean(values)
            median = statistics.median(values)
            stdev = statistics.stdev(values)
            item = {"engine": engine, "workload": workload, "repetitions_ms": values, "result_validation": runs[engine][2]["result_validation"][workload], "mean_ms": round(mean, 3), "median_ms": round(median, 3), "sample_stdev_ms": round(stdev, 3), "min_ms": round(min(values), 3), "max_ms": round(max(values), 3), "coefficient_of_variation_pct": round(stdev / mean * 100, 2) if mean else None}
            by_engine[engine][workload] = item
            detail_rows.append({k: v for k, v in item.items() if k not in ("repetitions_ms", "result_validation")} | {"result_validation_passed": all(check.get("passed") is True for check in item["result_validation"]), "result_validation_evidence_json": json.dumps(item["result_validation"], sort_keys=True), "mysql_over_postgresql_mean_ratio": None, "lower_mean_engine": None})
    comparisons = []
    for workload in EXPECTED_WORKLOADS:
        mysql_mean = by_engine["mysql"][workload]["mean_ms"]
        pg_mean = by_engine["postgresql"][workload]["mean_ms"]
        ratio = mysql_mean / pg_mean
        lower = "mysql" if mysql_mean < pg_mean else "postgresql" if pg_mean < mysql_mean else "tie"
        comparisons.append({"workload": workload, "mysql_mean_ms": mysql_mean, "postgresql_mean_ms": pg_mean, "mysql_over_postgresql_mean_ratio": round(ratio, 3), "lower_mean_engine_for_this_run_only": lower})
        for row in detail_rows:
            if row["workload"] == workload:
                row["mysql_over_postgresql_mean_ratio"] = round(ratio, 3)
                row["lower_mean_engine"] = lower
    summary = {
        "record_type": "paired_run_summary",
        "result_type": "empirical_client_observation_summary",
        "claim_boundary": f"One paired {scale // 1_000_000}M-row run on a shared ephemeral GitHub-hosted runner. Descriptive only; not a stable winner or a reproduction of the paper.",
        "workflow_run_id": mysql_meta["workflow_run_id"],
        "workflow_run_number": mysql_meta["workflow_run_number"],
        "source_revision": mysql_meta["source_revision"],
        "runner_profile": mysql_runner_profile,
        "scale_rows": scale,
        "engines": {engine: {"version": runs[engine][0]["engine_version"], "driver_version": runs[engine][0]["driver_version"], "run_id": runs[engine][0]["run_id"], "engine_order": runs[engine][0]["engine_order"], "batch_memory": {key: value for key, value in runs[engine][2].items() if key != "result_validation"}, "host_disk_observation": runs[engine][0]["host_disk_observation"], "database_storage_observation": runs[engine][0]["database_storage_observation"]} for engine in EXPECTED_ENGINES},
        "method": {"repetitions": EXPECTED_REPETITIONS, "warmups": 1, "write_rows": int(mysql_meta.get("write_rows", 0)), "sum_validation_mode": "prepared_dataset_oracle" if mysql_meta.get("expected_sum_cents") is not None else "external_dataset_non_null_only", "expected_sum_cents": mysql_meta.get("expected_sum_cents"), "timing_boundary": mysql_meta["timing_boundary"], "cache_policy": mysql_meta["cache_policy"], "schema": "simplified customer/sales_order/write_probe", "memory_scope": "Peak database-container memory across the entire engine batch; not attributable to individual workloads."},
        "workload_summary": by_engine,
        "result_validation_contract": "per-repetition result-shape checks; not a row-by-row content equivalence audit",
        "paired_descriptive_comparison": comparisons,
        "interpretation_warning": "Do not infer a universal winner. This is one run, database defaults differ, cache state is uncontrolled, and measured timing includes full client fetch for SELECT/JOIN and commit for writes.",
        "scale_guard_evidence": guard_evidence
    }
    return summary, detail_rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", default="results", help="Directory containing both engine CSV/metadata/resource files")
    parser.add_argument("--scale", type=int, choices=(1_000_000, 3_000_000), default=1_000_000)
    args = parser.parse_args()
    directory = Path(args.directory)
    summary, rows = summarize(directory, args.scale)
    (directory / "paired-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (directory / "paired-summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"Validated paired run {summary['workflow_run_id']}: 2 engines × 6 workloads × 3 repetitions")
    print("Wrote paired-summary.json and paired-summary.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
