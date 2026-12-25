import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.summarize_sessions import aggregate, main, resource_rows, write_resource_csv


class MultiSessionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.paths = [self.root / "one.json", self.root / "two.json"]
        self.write_sessions()

    def tearDown(self):
        self.tmp.cleanup()

    def session(self, run_id, shift=0):
        workloads = ("select", "join", "count", "sum", "insert", "update")
        summary = {}
        for engine, factor in (("mysql", 2), ("postgresql", 1)):
            summary[engine] = {}
            for i, workload in enumerate(workloads):
                values = [(i + 10 + shift + offset) * factor for offset in (0, 1, 2)]
                summary[engine][workload] = {"repetitions_ms": values, "mean_ms": round(sum(values) / 3, 3)}
        return {
            "record_type": "paired_run_summary",
            "result_type": "empirical_client_observation_summary",
            "workflow_run_id": run_id, "source_revision": "abc",
            "scale_rows": 1000000,
            "method": {"timing_boundary": "client fetch and commit", "schema": "simplified", "repetitions": 3, "warmups": 1},
            "engines": {e: {"version": "test-version", "batch_memory": {
                "metric": "peak_database_container_memory_bytes", "peak_usage_bytes": 1000,
                "sample_count": 10, "scope": "entire engine benchmark batch: preparation and queries"
            }, "host_disk_observation": {
                "metric": "host_root_filesystem_free_bytes", "scope": "runner root filesystem; shared host capacity",
                "total_bytes_at_start": 10000, "free_bytes_at_start": 8000,
                "minimum_free_bytes_observed": 7000, "free_bytes_at_end": 7500,
                "sample_count": 10, "sample_interval_seconds": 1.0
            }} for e in ("mysql", "postgresql")},
            "workload_summary": summary,
        }

    def write_sessions(self):
        for path, data in zip(self.paths, (self.session("101"), self.session("102", 2))):
            path.write_text(json.dumps(data))

    def test_aggregates_session_means_and_direction_consistency(self):
        result, rows = aggregate(self.paths)
        self.assertEqual(result["independent_sessions"], 2)
        self.assertEqual(len(result["host_disk_observations"]["mysql"]), 2)
        self.assertEqual(len(rows), 12)
        self.assertEqual(result["direction_consistency"][0]["direction_consistency"], "postgresql")
        self.assertEqual(result["workload_summary"]["mysql"]["select"]["mean_of_session_means_ms"], 24.0)

    def test_rejects_single_session(self):
        with self.assertRaisesRegex(ValueError, "At least two"):
            aggregate(self.paths[:1])

    def test_rejects_duplicate_workflow_run(self):
        self.paths[1].write_text(json.dumps(self.session("101", 3)))
        with self.assertRaisesRegex(ValueError, "Duplicate workflow_run_id"):
            aggregate(self.paths)

    def test_rejects_mismatched_scale(self):
        data = self.session("102")
        data["scale_rows"] = 3000000
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "scale_rows"):
            aggregate(self.paths)

    def test_rejects_incomplete_workload(self):
        data = self.session("102")
        del data["workload_summary"]["mysql"]["sum"]
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "workload set is incomplete"):
            aggregate(self.paths)



    def test_rejects_different_repetition_policy(self):
        data = self.session("102")
        data["method"]["repetitions"] = 5
        for engine in ("mysql", "postgresql"):
            for item in data["workload_summary"][engine].values():
                item["repetitions_ms"] = [10, 11, 12, 13, 14]
                item["mean_ms"] = 12.0
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "method.repetitions"):
            aggregate(self.paths)

    def test_rejects_different_warmup_policy(self):
        data = self.session("102")
        data["method"]["warmups"] = 0
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "method.warmups"):
            aggregate(self.paths)

    def test_rejects_different_database_versions(self):
        data = self.session("102")
        data["engines"]["postgresql"]["version"] = "different-version"
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "engines.postgresql.version"):
            aggregate(self.paths)

    def test_rejects_non_finite_mean(self):
        data = self.session("102")
        data["workload_summary"]["mysql"]["select"]["mean_ms"] = float("nan")
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "invalid mean"):
            aggregate(self.paths)

    def test_rejects_incomplete_repetition_values(self):
        data = self.session("102")
        data["workload_summary"]["mysql"]["select"]["repetitions_ms"] = [10, 11]
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "exactly 3"):
            aggregate(self.paths)

    def test_rejects_mean_that_disagrees_with_repetitions(self):
        data = self.session("102")
        data["workload_summary"]["mysql"]["select"]["mean_ms"] = 999
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "does not match"):
            aggregate(self.paths)

    def test_rejects_missing_batch_memory_scope(self):
        data = self.session("102")
        del data["engines"]["mysql"]["batch_memory"]["scope"]
        self.paths[1].write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "whole-engine batch"):
            aggregate(self.paths)


    def test_resource_rows_keep_memory_and_disk_separate(self):
        result, _ = aggregate(self.paths)
        rows = resource_rows(result)
        self.assertEqual(len(rows), 8)
        self.assertEqual(sum(row["record_type"] == "batch_memory" for row in rows), 4)
        self.assertEqual(sum(row["record_type"] == "host_disk_headroom" for row in rows), 4)
        self.assertTrue(all(row["unit"] == "bytes" for row in rows))
        self.assertTrue(all(row["scope"] for row in rows))

    def test_resource_csv_writes_header_and_provenance(self):
        result, _ = aggregate(self.paths)
        target = self.root / "resources.csv"
        count = write_resource_csv(result, target)
        content = target.read_text(encoding="utf-8")
        self.assertEqual(count, 8)
        self.assertIn("host_disk_headroom", content)
        self.assertIn("batch_memory", content)
        self.assertIn("101", content)
        self.assertIn("102", content)

    def test_cli_writes_all_three_outputs(self):
        output = self.root / "cli-output"
        with patch("sys.argv", ["summarize_sessions.py", *(str(path) for path in self.paths),
                                "--output-dir", str(output)]):
            self.assertEqual(main(), 0)
        summary_path = output / "multi-session-summary.json"
        timing_path = output / "multi-session-summary.csv"
        resource_path = output / "multi-session-resources.csv"
        self.assertTrue(summary_path.is_file())
        self.assertTrue(timing_path.is_file())
        self.assertTrue(resource_path.is_file())
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        self.assertEqual(summary["independent_sessions"], 2)
        self.assertEqual(len(resource_path.read_text(encoding="utf-8").splitlines()), 9)

    def test_resource_csv_preserves_legacy_sessions_without_disk(self):
        data = self.session("102")
        for engine in ("mysql", "postgresql"):
            del data["engines"][engine]["host_disk_observation"]
        self.paths[1].write_text(json.dumps(data))
        result, _ = aggregate(self.paths)
        rows = resource_rows(result)
        self.assertEqual(sum(row["record_type"] == "host_disk_headroom" for row in rows), 2)
        self.assertEqual(sum(row["record_type"] == "batch_memory" for row in rows), 4)


if __name__ == "__main__":
    unittest.main()
