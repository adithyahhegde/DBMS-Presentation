import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DocumentationEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalogue = json.loads((ROOT / "data/recorded-results.json").read_text())
        cls.runs = [run for run in cls.catalogue["runs"] if run.get("scale_rows") == 1_000_000]
        cls.storage = [
            run for run in cls.runs
            if all(
                run.get("engines", {}).get(engine, {}).get("database_storage_observation")
                and run.get("engines", {}).get(engine, {}).get("host_disk_observation")
                for engine in ("mysql", "postgresql")
            )
        ]
        cls.latest = max(cls.runs, key=lambda run: int(run["workflow_run_number"]))
        ids = ", ".join(f'#{run["workflow_run_number"]}' for run in sorted(cls.storage, key=lambda r: int(r["workflow_run_number"])))
        cls.snapshot = (
            f'Current catalogue: {len(cls.runs)} paired 1M timing sessions; '
            f'{len(cls.storage)} storage-observed sessions ({ids}). '
            f'Latest successful paired run: #{cls.latest["workflow_run_number"]} '
            f'(workflow run ID {cls.latest["workflow_run_id"]}).'
        )

    def test_current_catalogue_snapshot_matches_readme_spec_and_scale_report(self):
        for filename in ("README.md", "BENCHMARK_SPEC.md", "SCALE_FEASIBILITY.md"):
            with self.subTest(filename=filename):
                self.assertIn(self.snapshot, (ROOT / filename).read_text())

    def test_documentation_does_not_reintroduce_superseded_run_25_counts(self):
        for filename in ("README.md", "BENCHMARK_SPEC.md"):
            content = (ROOT / filename).read_text()
            self.assertNotIn("As of run #25, four independent sessions", content)
            self.assertNotIn("As of main-branch run #25", content)

    def test_original_article_methodology_is_not_asserted_without_full_text(self):
        spec = (ROOT / "BENCHMARK_SPEC.md").read_text()
        self.assertIn("publisher's full text was not accessible", spec)
        self.assertIn("Original article verification status", spec)
        self.assertNotIn("The ScienceDirect article page was re-opened for this iteration.", spec)
        self.assertNotIn("three cold-start runs, no warm-up", spec)
        self.assertNotIn("grocery-store schema normalized to 3NF", spec)

    def test_catalogue_contains_only_1m_timing_sessions(self):
        self.assertTrue(self.runs)
        self.assertEqual(len(self.runs), len(self.catalogue["runs"]))
        self.assertGreaterEqual(len(self.storage), 3)


if __name__ == "__main__":
    unittest.main()
