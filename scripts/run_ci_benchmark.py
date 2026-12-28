#!/usr/bin/env python3
"""Run one real DB benchmark while sampling its Docker service-container memory."""
from __future__ import annotations

import argparse
from decimal import Decimal
import json
import os
import platform
import re
import select
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

UNITS = {
    "B": 1, "KB": 1000, "MB": 1000**2, "GB": 1000**3, "TB": 1000**4,
    "KIB": 1024, "MIB": 1024**2, "GIB": 1024**3, "TIB": 1024**4,
}


def strip_terminal_control_sequences(value: str) -> str:
    """Remove ANSI CSI sequences and non-printing terminal controls from Docker CLI output."""
    value = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", value)
    return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value).replace("\r", "")


def parse_bytes(value: str) -> int:
    value = strip_terminal_control_sequences(value).strip()
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([A-Za-z]+)\s*", value)
    if not match:
        raise ValueError("Unrecognised Docker memory value: " + value)
    unit = match.group(2).upper()
    if unit not in UNITS:
        raise ValueError("Unsupported Docker memory unit: " + unit)
    return int(Decimal(match.group(1)) * UNITS[unit])


def parse_memory_usage(value: str) -> tuple[int, int]:
    parts = value.split("/")
    if len(parts) != 2:
        raise ValueError("Expected Docker MEM USAGE / LIMIT, got: " + value)
    return parse_bytes(parts[0]), parse_bytes(parts[1])


def host_memory_total_bytes() -> int | None:
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        pass
    try:
        return os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES")
    except (ValueError, OSError, AttributeError):
        return None


def disk_capacity_snapshot(path: str = "/") -> dict:
    """Return host filesystem capacity; this is not database-volume attribution."""
    usage = shutil.disk_usage(path)
    return {"total_bytes": usage.total, "used_bytes": usage.used, "free_bytes": usage.free}


def docker_storage_snapshot(container_id: str, engine: str) -> dict:
    """Measure the engine data mount and container writable layer at one boundary."""
    data_directory = {
        "postgresql": "/var/lib/postgresql/data",
        "mysql": "/var/lib/mysql",
    }[engine]
    result = subprocess.run(
        ["docker", "inspect", "--size", "--format", "{{json .}}", container_id],
        check=True, capture_output=True, text=True,
    )
    inspected = json.loads(result.stdout)
    mounts = inspected.get("Mounts") or []
    mount = next((item for item in mounts if item.get("Destination") == data_directory), None)
    if not mount or not mount.get("Source"):
        raise RuntimeError(f"Expected database data mount {data_directory} was not found; refusing to report host disk as database storage.")
    du = subprocess.run(
        ["sudo", "du", "-sb", "--", mount["Source"]],
        check=True, capture_output=True, text=True,
    )
    try:
        volume_bytes = int(du.stdout.split()[0])
    except (ValueError, IndexError) as exc:
        raise RuntimeError("Could not parse database data-mount size from du -sb.") from exc
    writable_layer_bytes = inspected.get("SizeRw")
    if not isinstance(writable_layer_bytes, int) or writable_layer_bytes < 0:
        raise RuntimeError("Docker did not return a valid container writable-layer size.")
    return {
        "data_directory": data_directory,
        "mount_type": mount.get("Type"),
        "volume_bytes": volume_bytes,
        "container_writable_layer_bytes": writable_layer_bytes,
    }


def storage_observation(start: dict, end: dict, engine: str) -> dict:
    if start["data_directory"] != end["data_directory"] or start["mount_type"] != end["mount_type"]:
        raise RuntimeError("Database storage mount identity changed during the benchmark batch.")
    return {
        "metric": "database_data_volume_bytes",
        "scope": "database data mount size measured at engine-batch boundaries; excludes transient peak usage and shared host filesystem overhead",
        "source": "sudo du -sb of the exact Docker mount source identified by docker inspect; Docker SizeRw for the container writable layer",
        "engine": engine,
        "data_directory": start["data_directory"],
        "mount_type": start["mount_type"],
        "measurement_boundary": "immediately before data preparation and immediately after all benchmark workloads",
        "sampling_method": "two boundary snapshots only; not a peak or time-series measurement",
        "volume_bytes_at_start": start["volume_bytes"],
        "volume_bytes_at_end": end["volume_bytes"],
        "volume_growth_bytes": end["volume_bytes"] - start["volume_bytes"],
        "container_writable_layer_bytes_at_start": start["container_writable_layer_bytes"],
        "container_writable_layer_bytes_at_end": end["container_writable_layer_bytes"],
        "container_writable_layer_growth_bytes": end["container_writable_layer_bytes"] - start["container_writable_layer_bytes"],
    }


def docker_stats(container_id: str) -> tuple[int, int]:
    result = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", container_id],
        check=True, capture_output=True, text=True,
    )
    return parse_memory_usage(result.stdout.strip())



def append_memory_sample(samples: list[dict], elapsed_seconds: float, memory_usage_line: str) -> bool:
    """Append a valid observation; ignore terminal-only frame updates."""
    normalized = strip_terminal_control_sequences(memory_usage_line).strip()
    # Docker's interactive renderer may emit standalone CSI erase-line (ESC[K)
    # records. They carry no measurement; non-empty malformed payloads stay fatal.
    if not normalized:
        return False
    usage, limit = parse_memory_usage(normalized)
    samples.append({
        "elapsed_seconds": round(float(elapsed_seconds), 3),
        "usage_bytes": usage,
        "limit_bytes": limit,
    })
    return True


def memory_sampling_quality(samples: list[dict], requested_interval_seconds: float) -> dict:
    """Validate each Docker observation and describe cadence without implying continuous capture."""
    if not isinstance(requested_interval_seconds, (int, float)) or isinstance(requested_interval_seconds, bool):
        raise ValueError("Requested memory sample interval must be numeric.")
    if not (0 < requested_interval_seconds < float("inf")):
        raise ValueError("Requested memory sample interval must be finite and positive.")
    if not isinstance(samples, list) or len(samples) < 2:
        raise ValueError("At least two memory samples are required to describe sampling cadence.")
    elapsed = []
    limits = set()
    for sample in samples:
        if not isinstance(sample, dict):
            raise ValueError("Each memory sample must be an object.")
        value = sample.get("elapsed_seconds")
        usage = sample.get("usage_bytes")
        limit = sample.get("limit_bytes")
        if not isinstance(value, (int, float)) or isinstance(value, bool) or not (0 <= value < float("inf")):
            raise ValueError("Memory sample elapsed times must be finite non-negative numbers.")
        if not isinstance(usage, int) or isinstance(usage, bool) or usage < 0:
            raise ValueError("Memory sample usage must be a non-negative integer byte count.")
        if not isinstance(limit, int) or isinstance(limit, bool) or limit <= 0:
            raise ValueError("Memory sample limit must be a positive integer byte count.")
        elapsed.append(float(value))
        limits.add(limit)
    if len(limits) != 1:
        raise ValueError("Container memory limit changed during the engine batch.")
    gaps = [later - earlier for earlier, later in zip(elapsed, elapsed[1:])]
    if any(gap <= 0 for gap in gaps):
        raise ValueError("Memory sample elapsed times must be strictly increasing.")
    return {
        "sample_count": len(samples),
        "requested_interval_seconds": float(requested_interval_seconds),
        "observed_span_seconds": round(elapsed[-1] - elapsed[0], 3),
        "minimum_observed_gap_seconds": round(min(gaps), 3),
        "maximum_observed_gap_seconds": round(max(gaps), 3),
    }


def docker_limits(container_id: str) -> dict:
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{.HostConfig.NanoCpus}} {{.HostConfig.Memory}}", container_id],
        check=True, capture_output=True, text=True,
    )
    values = result.stdout.strip().split()
    if len(values) != 2:
        raise RuntimeError("Could not read the database container resource limits.")
    nano_cpus, memory_bytes = map(int, values)
    return {
        "cpu_limit_cores": nano_cpus / 1_000_000_000 if nano_cpus else None,
        "memory_limit_bytes": memory_bytes or None,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", choices=("postgresql", "mysql"), required=True)
    parser.add_argument("--container-id", required=True)
    parser.add_argument("--scale", type=int, choices=(1_000_000, 3_000_000), default=1_000_000)
    parser.add_argument("--output", required=True)
    parser.add_argument("--sample-interval", type=float, default=1.0)
    args = parser.parse_args()
    if args.sample_interval < 0.5:
        parser.error("--sample-interval must be at least 0.5 seconds")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    metadata_path = output.with_suffix(".metadata.json")
    resource_path = output.with_suffix(".resources.json")
    limits = docker_limits(args.container_id)
    workspace_disk = shutil.disk_usage(output.parent)
    samples = []
    disk_samples = [disk_capacity_snapshot("/")]
    storage_start = docker_storage_snapshot(args.container_id, args.engine)
    run_started_at = datetime.now(timezone.utc).isoformat()

    command = [
        sys.executable, "-m", "benchmark.runner",
        "--engine", args.engine,
        "--scale", str(args.scale),
        "--workloads", "select", "join", "count", "sum", "insert", "update",
        "--repetitions", "3",
        "--warmups", "1",
        "--write-rows", "10000",
        "--prepare", "--allow-destructive-prepare",
        "--output", str(output),
    ]
    # Keep Docker's stats stream open while SQL runs. Repeated --no-stream
    # invocations serialize CLI/daemon startup latency with the workload and
    # produced roughly two-second gaps despite a one-second target.
    stats_process = subprocess.Popen(
        ["docker", "stats", "--format", "{{.MemUsage}}", args.container_id],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1,
    )
    process = None
    started = time.monotonic()
    try:
        # Start the workload inside the cleanup scope: if process creation
        # fails, the already-running Docker stats child is still reaped.
        process = subprocess.Popen(command)
        if stats_process.stdout is None:
            raise RuntimeError("Docker stats stream did not expose stdout.")
        while process.poll() is None:
            readable, _, _ = select.select([stats_process.stdout], [], [], 0.1)
            if not readable:
                if stats_process.poll() is not None:
                    raise RuntimeError(
                        "Docker stats stream exited before the benchmark completed "
                        f"(exit code {stats_process.returncode})."
                    )
                continue
            line = stats_process.stdout.readline()
            if not line:
                raise RuntimeError(
                    "Docker stats stream ended before the benchmark completed "
                    f"(exit code {stats_process.poll()})."
                )
            if append_memory_sample(samples, time.monotonic() - started, line):
                disk_samples.append(disk_capacity_snapshot("/"))
        return_code = process.wait()
    finally:
        if process is not None and process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        if stats_process.poll() is None:
            stats_process.terminate()
        try:
            stats_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            stats_process.kill()
            stats_process.wait(timeout=5)
        if stats_process.stdout:
            stats_process.stdout.close()

    if return_code:
        return return_code
    # A final one-shot observation brackets the end of the engine batch even
    # when the streaming daemon's last update preceded process completion.
    usage, limit = docker_stats(args.container_id)
    append_memory_sample(samples, time.monotonic() - started, f"{usage} B / {limit} B")
    disk_samples.append(disk_capacity_snapshot("/"))

    if not samples:
        raise RuntimeError("No Docker memory samples were collected.")
    storage_end = docker_storage_snapshot(args.container_id, args.engine)
    storage = storage_observation(storage_start, storage_end, args.engine)
    peak = max(samples, key=lambda item: item["usage_bytes"])
    memory = {
        "metric": "peak_database_container_memory_bytes",
        "peak_usage_bytes": peak["usage_bytes"],
        "container_memory_limit_bytes": peak["limit_bytes"],
        "sample_count": len(samples),
        "sample_interval_seconds": args.sample_interval,
        "sampling_mode": "streaming docker stats CLI with one final boundary observation",
        "sampling_quality": memory_sampling_quality(samples, args.sample_interval),
        "peak_definition": "maximum observed Docker stats sample; transient peaks between samples may be missed",
        "scope": "entire engine benchmark batch: data preparation, warm-ups and all measured workloads; not attributable to an individual SQL statement",
        "source": "docker stats .MemUsage on a Linux GitHub-hosted runner; Docker CLI memory usage subtracts cache",
        "started_at": run_started_at,
    }
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    metadata["source_revision"] = os.getenv("GITHUB_SHA")
    metadata["workflow_run_id"] = os.getenv("GITHUB_RUN_ID")
    metadata["workflow_run_number"] = os.getenv("GITHUB_RUN_NUMBER")
    metadata["workflow_run_attempt"] = os.getenv("GITHUB_RUN_ATTEMPT")
    metadata["engine_order"] = os.getenv("BENCHMARK_ENGINE_ORDER")
    metadata["hosted_runner"] = {
        "provider": "GitHub-hosted Actions runner",
        "os": platform.platform(),
        "architecture": platform.machine(),
        "logical_cpu_count": os.cpu_count(),
        "host_memory_total_bytes": host_memory_total_bytes(),
        "runner_image_os": os.getenv("ImageOS"),
        "runner_image_version": os.getenv("ImageVersion"),
        "workspace_filesystem_total_bytes": workspace_disk.total,
        "workspace_filesystem_free_bytes_before_engine_run": workspace_disk.free,
        "container_limits": limits,
    }
    metadata["host_disk_observation"] = {
        "metric": "host_root_filesystem_free_bytes",
        "scope": "runner root filesystem; shared host capacity, not attributable to either database container or its writable layer",
        "sample_interval_seconds": args.sample_interval,
        "sampling_mode": "disk snapshots taken when streaming memory observations arrive plus batch boundaries",
        "sample_count": len(disk_samples),
        "total_bytes_at_start": disk_samples[0]["total_bytes"],
        "free_bytes_at_start": disk_samples[0]["free_bytes"],
        "minimum_free_bytes_observed": min(item["free_bytes"] for item in disk_samples),
        "free_bytes_at_end": disk_samples[-1]["free_bytes"],
    }
    metadata["memory_measurement"] = memory
    metadata["database_storage_observation"] = storage
    metadata["memory_metric"] = memory["metric"]
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    resource_path.write_text(json.dumps({"engine": args.engine, "scale_rows": args.scale, **memory, "host_disk_observation": metadata["host_disk_observation"], "database_storage_observation": storage}, indent=2), encoding="utf-8")
    print("Peak database-container memory: %s bytes (%s samples)" % (memory["peak_usage_bytes"], len(samples)))
    print("Minimum host root-filesystem free space: %s bytes (%s samples)" % (metadata["host_disk_observation"]["minimum_free_bytes_observed"], len(disk_samples)))
    print("Database data-volume growth: %s bytes; writable-layer growth: %s bytes" % (storage["volume_growth_bytes"], storage["container_writable_layer_growth_bytes"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
