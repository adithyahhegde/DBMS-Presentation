#!/usr/bin/env python3
"""Run one real DB benchmark while sampling its Docker service-container memory."""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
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


def parse_bytes(value: str) -> int:
    match = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*([A-Za-z]+)\s*", value)
    if not match:
        raise ValueError("Unrecognised Docker memory value: " + value)
    unit = match.group(2).upper()
    if unit not in UNITS:
        raise ValueError("Unsupported Docker memory unit: " + unit)
    return int(float(match.group(1)) * UNITS[unit])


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


def docker_stats(container_id: str) -> tuple[int, int]:
    result = subprocess.run(
        ["docker", "stats", "--no-stream", "--format", "{{.MemUsage}}", container_id],
        check=True, capture_output=True, text=True,
    )
    return parse_memory_usage(result.stdout.strip())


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
    parser.add_argument("--scale", type=int, choices=(1_000_000,), default=1_000_000)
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
    process = subprocess.Popen(command)
    started = time.monotonic()
    next_sample = started
    try:
        while process.poll() is None:
            now = time.monotonic()
            if now >= next_sample:
                usage, limit = docker_stats(args.container_id)
                samples.append({"elapsed_seconds": round(now - started, 3), "usage_bytes": usage, "limit_bytes": limit})
                disk_samples.append(disk_capacity_snapshot("/"))
                next_sample = now + args.sample_interval
            time.sleep(0.1)
        return_code = process.wait()
        usage, limit = docker_stats(args.container_id)
        samples.append({"elapsed_seconds": round(time.monotonic() - started, 3), "usage_bytes": usage, "limit_bytes": limit})
        disk_samples.append(disk_capacity_snapshot("/"))
        if return_code:
            return return_code
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=10)

    if not samples:
        raise RuntimeError("No Docker memory samples were collected.")
    peak = max(samples, key=lambda item: item["usage_bytes"])
    memory = {
        "metric": "peak_database_container_memory_bytes",
        "peak_usage_bytes": peak["usage_bytes"],
        "container_memory_limit_bytes": peak["limit_bytes"],
        "sample_count": len(samples),
        "sample_interval_seconds": args.sample_interval,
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
        "sample_count": len(disk_samples),
        "total_bytes_at_start": disk_samples[0]["total_bytes"],
        "free_bytes_at_start": disk_samples[0]["free_bytes"],
        "minimum_free_bytes_observed": min(item["free_bytes"] for item in disk_samples),
        "free_bytes_at_end": disk_samples[-1]["free_bytes"],
    }
    metadata["memory_measurement"] = memory
    metadata["memory_metric"] = memory["metric"]
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    resource_path.write_text(json.dumps({"engine": args.engine, "scale_rows": args.scale, **memory, "host_disk_observation": metadata["host_disk_observation"]}, indent=2), encoding="utf-8")
    print("Peak database-container memory: %s bytes (%s samples)" % (memory["peak_usage_bytes"], len(samples)))
    print("Minimum host root-filesystem free space: %s bytes (%s samples)" % (metadata["host_disk_observation"]["minimum_free_bytes_observed"], len(disk_samples)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
