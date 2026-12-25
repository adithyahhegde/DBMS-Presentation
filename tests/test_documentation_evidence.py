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

    def test_scale_report_uses_current_catalogue_and_projection(self):
        report = (ROOT / "SCALE_FEASIBILITY.md").read_text()
        self.assertIn(self.snapshot, report)
        self.assertIn("fixed 4,200,000,000-byte operational reserve", report)
        self.assertIn("14 GB SSD capacity", report)
        self.assertNotIn("14 GB free-space guarantee", report)
        self.assertIn("run #28 assessment was generated under the superseded 14 GB free-space assumption", report)
        self.assertIn("1,179,009,756 B", report)
        self.assertIn("2,358,019,512 B", report)
        self.assertIn("15,982–15,983 MiB", report)
        self.assertNotIn("The published catalogue contains eight paired 1M timing sessions", report)
        self.assertNotIn("latest catalogue state — run #26", report.lower())
        self.assertNotIn("latest inspected main-branch evidence — run #27", report.lower())

    def test_spec_counts_six_statements_in_four_categories(self):
        spec = (ROOT / "BENCHMARK_SPEC.md").read_text()
        self.assertIn("Four categories, represented by six separately timed statements:", spec)
        self.assertIn("four dashboard categories expand to six separately timed statements", spec.lower())
        self.assertNotIn("five concrete tests", spec)
        self.assertNotIn("eventual implementation must keep equivalent logical work", spec)

    def test_original_article_methodology_is_grounded_in_accessible_full_text(self):
        spec = (ROOT / "BENCHMARK_SPEC.md").read_text()
        notes = (ROOT / "PAPER_SOURCE_NOTES.md").read_text()
        readme = (ROOT / "README.md").read_text()
        self.assertIn("reviewed on 26 December 2026", spec)
        self.assertIn("MySQL 8.0.37", notes)
        self.assertIn("PostgreSQL 13.0", notes)
        self.assertIn("SQL Server 2019 Update 30", notes)
        self.assertIn("Oracle Database 19c", notes)
        self.assertIn("13,550,551", notes)
        self.assertIn("does not describe a database-server restart", notes)
        self.assertIn("independently verified buffer-cache / OS page-cache flush", notes)
        self.assertIn("does not precisely identify the memory API", notes)
        self.assertIn("units, or per-query attribution procedure", notes)
        self.assertIn("ScienceDirect full text was reviewed on 26 December 2026", readme)
        self.assertNotIn("publisher's full text was not accessible", spec)

    def test_runner_ssd_capacity_is_not_misrepresented_as_free_space(self):
        for filename in ("README.md", "BENCHMARK_RUNNER.md", "SCALE_FEASIBILITY.md"):
            content = (ROOT / filename).read_text()
            self.assertNotIn("14 GB guaranteed-free-space baseline", content)
            self.assertNotIn("14 GB free guaranteed", content)
        report = (ROOT / "SCALE_FEASIBILITY.md").read_text()
        self.assertIn("Not currently reviewable", report)
        self.assertIn("previous report is superseded", report)
        progress = (ROOT / "PROGRESS.md").read_text()
        self.assertIn("Correct runner SSD-capacity interpretation", progress)
        self.assertIn("not a valid current assumption", progress)

    def test_catalogue_contains_only_1m_timing_sessions(self):
        self.assertTrue(self.runs)
        self.assertEqual(len(self.runs), len(self.catalogue["runs"]))
        self.assertGreaterEqual(len(self.storage), 3)


if __name__ == "__main__":
    unittest.main()
