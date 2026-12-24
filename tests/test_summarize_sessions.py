import json
import tempfile
import unittest
from pathlib import Path
from scripts.summarize_sessions import aggregate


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
            summary[engine] = {
                w: {"mean_ms": (i + 10 + shift) * factor}
                for i, w in enumerate(workloads)
            }
        return {
            "record_type": "paired_run_summary",
            "result_type": "empirical_client_observation_summary",
            "workflow_run_id": run_id, "source_revision": "abc",
            "scale_rows": 1000000,
            "method": {"timing_boundary": "client fetch and commit", "schema": "simplified"},
            "engines": {e: {"batch_memory": {"peak_usage_bytes": 1000, "sample_count": 10, "scope": "batch"}} for e in ("mysql", "postgresql")},
            "workload_summary": summary,
        }

    def write_sessions(self):
        for path, data in zip(self.paths, (self.session("101"), self.session("102", 2))):
            path.write_text(json.dumps(data))

    def test_aggregates_session_means_and_direction_consistency(self):
        result, rows = aggregate(self.paths)
        self.assertEqual(result["independent_sessions"], 2)
        self.assertEqual(len(rows), 12)
        self.assertEqual(result["direction_consistency"][0]["direction_consistency"], "postgresql")
        self.assertEqual(result["workload_summary"]["mysql"]["select"]["mean_of_session_means_ms"], 22.0)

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


if __name__ == "__main__":
    unittest.main()
