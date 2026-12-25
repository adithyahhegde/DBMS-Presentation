#!/usr/bin/env python3
"""Pool independent paired benchmark sessions without treating repetitions as independent sessions."""
from __future__ import annotations
import argparse, csv, json, math, statistics
from pathlib import Path

ENGINES = ("mysql", "postgresql")
WORKLOADS = ("select", "join", "count", "sum", "insert", "update")


def load_session(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {path}: {exc}") from exc
    if data.get("record_type") != "paired_run_summary" or data.get("result_type") != "empirical_client_observation_summary":
        raise ValueError(f"{path}: not a validated paired-run summary")
    if not data.get("workflow_run_id") or not data.get("source_revision"):
        raise ValueError(f"{path}: missing workflow/run provenance")
    method = data.get("method")
    if not isinstance(method, dict):
        raise ValueError(f"{path}: missing method metadata")
    repetitions, warmups = method.get("repetitions"), method.get("warmups")
    if not isinstance(repetitions, int) or isinstance(repetitions, bool) or repetitions < 1:
        raise ValueError(f"{path}: method.repetitions must be a positive integer")
    if not isinstance(warmups, int) or isinstance(warmups, bool) or warmups < 0:
        raise ValueError(f"{path}: method.warmups must be a non-negative integer")
    for field in ("schema", "timing_boundary"):
        if not isinstance(method.get(field), str) or not method[field].strip():
            raise ValueError(f"{path}: missing method.{field}")
    if set(data.get("engines", {})) != set(ENGINES):
        raise ValueError(f"{path}: expected exactly MySQL and PostgreSQL")
    if set(data.get("workload_summary", {})) != set(ENGINES):
        raise ValueError(f"{path}: missing per-engine workload summaries")
    for engine in ENGINES:
        engine_meta = data["engines"][engine]
        if not isinstance(engine_meta.get("version"), str) or not engine_meta["version"].strip():
            raise ValueError(f"{path}: missing exact {engine} version")
        memory = engine_meta.get("batch_memory")
        if not isinstance(memory, dict) or memory.get("metric") != "peak_database_container_memory_bytes":
            raise ValueError(f"{path}: missing {engine} batch-memory metric")
        peak = memory.get("peak_usage_bytes")
        samples = memory.get("sample_count")
        if not isinstance(peak, (int, float)) or isinstance(peak, bool) or not math.isfinite(peak) or peak <= 0:
            raise ValueError(f"{path}: invalid {engine} batch-memory peak")
        if not isinstance(samples, int) or isinstance(samples, bool) or samples < 2:
            raise ValueError(f"{path}: invalid {engine} batch-memory sample count")
        if "entire engine benchmark batch" not in str(memory.get("scope", "")):
            raise ValueError(f"{path}: {engine} memory scope is not a whole-engine batch observation")
        disk = engine_meta.get("host_disk_observation")
        if disk is not None:
            keys = ("total_bytes_at_start", "free_bytes_at_start", "minimum_free_bytes_observed", "free_bytes_at_end")
            if not isinstance(disk, dict) or disk.get("metric") != "host_root_filesystem_free_bytes" or "runner root filesystem" not in str(disk.get("scope", "")):
                raise ValueError(f"{path}: invalid {engine} host disk observation")
            if any(not isinstance(disk.get(key), int) or isinstance(disk.get(key), bool) for key in keys):
                raise ValueError(f"{path}: invalid {engine} host disk byte values")
            total, start_free, minimum_free, end_free = (disk[key] for key in keys)
            if total <= 0 or any(value < 0 or value > total for value in (start_free, minimum_free, end_free)) or minimum_free > min(start_free, end_free):
                raise ValueError(f"{path}: {engine} host disk values exceed filesystem capacity")
            if not isinstance(disk.get("sample_count"), int) or disk["sample_count"] < 2 or not isinstance(disk.get("sample_interval_seconds"), (int, float)) or disk["sample_interval_seconds"] < 0.5:
                raise ValueError(f"{path}: invalid {engine} host disk sampling metadata")
        if set(data["workload_summary"][engine]) != set(WORKLOADS):
            raise ValueError(f"{path}: {engine} workload set is incomplete")
        for workload in WORKLOADS:
            item = data["workload_summary"][engine][workload]
            value = item.get("mean_ms")
            repetitions_ms = item.get("repetitions_ms")
            if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{path}: invalid mean for {engine}/{workload}")
            if not isinstance(repetitions_ms, list) or len(repetitions_ms) != repetitions or any(
                not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v) or v <= 0
                for v in repetitions_ms
            ):
                raise ValueError(f"{path}: {engine}/{workload} must contain exactly {repetitions} finite positive repetition values")
            if not math.isclose(float(value), round(statistics.mean(repetitions_ms), 3), rel_tol=0, abs_tol=0.001):
                raise ValueError(f"{path}: {engine}/{workload} mean does not match its repetition values")
    return data


def aggregate(paths: list[Path]) -> tuple[dict, list[dict]]:
    if len(paths) < 2:
        raise ValueError("At least two independent paired workflow sessions are required")
    sessions = [load_session(path) for path in paths]
    ids = [str(s["workflow_run_id"]) for s in sessions]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate workflow_run_id: repetitions from one workflow are not independent sessions")
    reference = sessions[0]
    for session in sessions[1:]:
        for field in ("scale_rows",):
            if session.get(field) != reference.get(field):
                raise ValueError(f"Sessions disagree on {field}")
        for field in ("timing_boundary", "schema", "repetitions", "warmups"):
            if session.get("method", {}).get(field) != reference.get("method", {}).get(field):
                raise ValueError(f"Sessions disagree on method.{field}")
        for engine in ENGINES:
            if session["engines"][engine]["version"] != reference["engines"][engine]["version"]:
                raise ValueError(f"Sessions disagree on engines.{engine}.version")
    comparisons = []
    rows = []
    per_engine = {}
    for engine in ENGINES:
        per_engine[engine] = {}
        for workload in WORKLOADS:
            values = [float(s["workload_summary"][engine][workload]["mean_ms"]) for s in sessions]
            item = {
                "engine": engine, "workload": workload, "independent_sessions": len(values),
                "session_mean_ms": values, "mean_of_session_means_ms": round(statistics.mean(values), 3),
                "median_session_mean_ms": round(statistics.median(values), 3),
                "min_session_mean_ms": round(min(values), 3), "max_session_mean_ms": round(max(values), 3),
                "sample_stdev_between_sessions_ms": round(statistics.stdev(values), 3) if len(values) > 1 else None,
            }
            per_engine[engine][workload] = item
            rows.append({k: v for k, v in item.items() if k != "session_mean_ms"})
    for workload in WORKLOADS:
        mysql = [float(s["workload_summary"]["mysql"][workload]["mean_ms"]) for s in sessions]
        pg = [float(s["workload_summary"]["postgresql"][workload]["mean_ms"]) for s in sessions]
        mysql_wins = sum(a < b for a, b in zip(mysql, pg))
        pg_wins = sum(b < a for a, b in zip(mysql, pg))
        comparisons.append({
            "workload": workload, "sessions_mysql_lower_mean": mysql_wins,
            "sessions_postgresql_lower_mean": pg_wins, "sessions_tied": len(sessions) - mysql_wins - pg_wins,
            "direction_consistency": "mysql" if mysql_wins == len(sessions) else "postgresql" if pg_wins == len(sessions) else "mixed_or_tied",
        })
    output = {
        "record_type": "multi_session_summary",
        "result_type": "empirical_client_observation_across_independent_workflow_sessions",
        "claim_boundary": "Descriptive aggregation of independent paired workflow sessions. The three repetitions inside each session are first reduced to that session's mean; sessions, not individual repetitions, are the aggregation units. No significance test or universal winner is claimed.",
        "independent_sessions": len(sessions), "workflow_run_ids": ids,
        "source_revisions": [s["source_revision"] for s in sessions],
        "scale_rows": reference["scale_rows"], "engines": list(ENGINES),
        "method": reference["method"], "workload_summary": per_engine,
        "direction_consistency": comparisons,
        "batch_memory_observations": {
            engine: [{"workflow_run_id": s["workflow_run_id"], "peak_usage_bytes": s["engines"][engine]["batch_memory"]["peak_usage_bytes"], "sample_count": s["engines"][engine]["batch_memory"]["sample_count"], "scope": s["engines"][engine]["batch_memory"].get("scope")} for s in sessions]
            for engine in ENGINES
        },
        "host_disk_observations": {
            engine: [{"workflow_run_id": s["workflow_run_id"], **s["engines"][engine]["host_disk_observation"]} for s in sessions if s["engines"][engine].get("host_disk_observation") is not None]
            for engine in ENGINES
        },
    }
    return output, rows



def resource_rows(result: dict) -> list[dict]:
    """Return separately scoped resource observations for a companion CSV."""
    rows = []
    for engine in ENGINES:
        for item in result.get("batch_memory_observations", {}).get(engine, []):
            rows.append({"record_type": "batch_memory", "workflow_run_id": str(item["workflow_run_id"]),
                "engine": engine, "metric": "peak_database_container_memory_bytes",
                "value": item["peak_usage_bytes"], "unit": "bytes", "sample_count": item["sample_count"],
                "sample_interval_seconds": "", "scope": item["scope"]})
        for item in result.get("host_disk_observations", {}).get(engine, []):
            rows.append({"record_type": "host_disk_headroom", "workflow_run_id": str(item["workflow_run_id"]),
                "engine": engine, "metric": item["metric"], "value": item["minimum_free_bytes_observed"],
                "unit": "bytes", "sample_count": item["sample_count"],
                "sample_interval_seconds": item["sample_interval_seconds"], "scope": item["scope"]})
    return rows


def write_resource_csv(result: dict, path: Path) -> int:
    """Write memory and host-disk observations without mixing their scopes."""
    rows = resource_rows(result)
    fields = ("record_type", "workflow_run_id", "engine", "metric", "value",
              "unit", "sample_count", "sample_interval_seconds", "scope")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("summaries", nargs="+", help="Paths to paired-summary.json files from separate workflow runs")
    parser.add_argument("--output-dir", default="multi-session-results")
    args = parser.parse_args()
    result, rows = aggregate([Path(p) for p in args.summaries])
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    (output / "multi-session-summary.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    with (output / "multi-session-summary.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    resource_count = write_resource_csv(result, output / "multi-session-resources.csv")
    print(f"Aggregated {result['independent_sessions']} independent paired sessions at {result['scale_rows']:,} rows.")
    print(f"Wrote multi-session-summary.json, multi-session-summary.csv and {resource_count} resource rows to multi-session-resources.csv")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
