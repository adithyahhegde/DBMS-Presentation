#!/usr/bin/env python3
"""Capture runner filesystem topology for diagnosis; never a benchmark metric."""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def capture_command(argv: list[str]) -> dict:
    """Capture a diagnostic command without hiding an unavailable utility."""
    try:
        result = subprocess.run(argv, capture_output=True, text=True, check=False)
    except OSError as exc:
        return {"argv": argv, "returncode": None, "available": False, "stdout": "", "error": str(exc)}
    return {"argv": argv, "returncode": result.returncode, "available": result.returncode == 0, "stdout": result.stdout.strip()}


def filesystem_record(path: str) -> dict:
    usage = shutil.disk_usage(path)
    mount_command = capture_command(["findmnt", "--json", "--target", path, "--output", "SOURCE,FSTYPE,TARGET,OPTIONS"])
    mount = None
    if mount_command["available"]:
        try:
            entries = json.loads(mount_command["stdout"]).get("filesystems") or []
            if len(entries) == 1:
                item = entries[0]
                mount = {"source": item.get("source"), "filesystem_type": item.get("fstype"),
                         "target": item.get("target"), "options": item.get("options")}
        except (json.JSONDecodeError, TypeError):
            mount = None
    return {
        "path": path, "capacity_bytes": usage.total, "used_bytes": usage.used, "free_bytes": usage.free,
        "mount": mount, "findmnt": mount_command,
        "df": capture_command(["df", "-B1", "-T", "--", path]),
    }


def collect(workspace: str | None = None) -> dict:
    workspace_path = workspace or os.getenv("GITHUB_WORKSPACE") or str(Path.cwd())
    return {
        "record_type": "runner_filesystem_diagnostics",
        "result_type": "infrastructure_diagnostic_not_performance_measurement",
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "runner": {
            "provider": "GitHub-hosted Actions runner", "platform": platform.platform(),
            "architecture": platform.machine(), "logical_cpu_count": os.cpu_count(),
            "runner_image_os": os.getenv("ImageOS"), "runner_image_version": os.getenv("ImageVersion"),
        },
        "filesystems": {"root": filesystem_record("/"), "workspace": filesystem_record(workspace_path)},
        "block_devices": capture_command(["lsblk", "--bytes", "--json", "--output",
                                           "NAME,TYPE,SIZE,PKNAME,MOUNTPOINTS,ROTA,MODEL"]),
        "interpretation": (
            "Diagnostic inventory only. Root/workspace capacity and block-device inventory are not a claim "
            "about guaranteed free benchmark storage. This record is not query time, database memory, "
            "or database-volume size. This diagnostic is not a performance metric."
        ),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = collect(args.workspace)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except (OSError, RuntimeError, ValueError) as exc:
        print(f"Runner filesystem diagnostic failed: {exc}", file=sys.stderr)
        return 2
    print(f"Wrote runner filesystem diagnostic: {args.output}")
    print("Diagnostic only; no benchmark metric or capacity authorization was produced.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
