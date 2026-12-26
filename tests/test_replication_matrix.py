import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ReplicationMatrixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = (ROOT / "REPLICATION_MATRIX.md").read_text(encoding="utf-8")
        cls.dashboard = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.notes = (ROOT / "PAPER_SOURCE_NOTES.md").read_text(encoding="utf-8")

    def test_matrix_covers_all_material_methodological_differences(self):
        required = (
            "Database engines", "Execution environment", "Dataset and schema",
            "Scale points", "Workload set", "Write procedure",
            "Repetitions and cache", "Timing boundary", "Memory",
            "Concurrency and workload realism", "Other comparisons",
        )
        for heading in required:
            with self.subTest(heading=heading):
                self.assertIn(f"| {heading} |", self.matrix)

    def test_matrix_preserves_the_four_category_six_statement_contract(self):
        for term in ("SELECT", "JOIN", "COUNT", "SUM", "INSERT", "UPDATE", "TRUNCATE"):
            with self.subTest(term=term):
                self.assertIn(term, self.matrix)
        self.assertIn("Four categories", (ROOT / "BENCHMARK_SPEC.md").read_text())
        self.assertIn("TRUNCATE", self.notes)
        self.assertIn("excludes", self.notes)

    def test_matrix_keeps_paper_and_benchmark_sources_linked(self):
        self.assertIn("PAPER_SOURCE_NOTES.md", self.matrix)
        self.assertIn("BENCHMARK_SPEC.md", self.matrix)
        self.assertIn("10.1016/j.procs.2025.08.268", self.matrix)
        self.assertIn("Google Cloud database benchmarking guidance", self.matrix)
        self.assertIn("Grafana database observability", self.matrix)

    def test_matrix_does_not_overstate_scale_or_validation(self):
        self.assertIn("17 paired 1M timing sessions", self.matrix)
        self.assertIn("11 have storage observations", self.matrix)
        self.assertIn("No 3M empirical run is published", self.matrix)
        self.assertIn("5M path remains disabled", self.matrix)
        self.assertIn("cannot validate the paper's four-engine conclusions", self.matrix)
        self.assertNotIn("3M benchmark results show", self.matrix)
        self.assertNotIn("full validation", self.matrix.lower())

    def test_matrix_is_reachable_from_dashboard_and_project_docs(self):
        self.assertIn('href="REPLICATION_MATRIX.md"', self.dashboard)
        self.assertIn("paper-to-lab replication matrix", self.dashboard.lower())
        self.assertIn("[REPLICATION_MATRIX.md](REPLICATION_MATRIX.md)", self.readme)
        self.assertIn("REPLICATION_MATRIX.md", (ROOT / "DESIGN.md").read_text())

    def test_readme_scale_snapshot_matches_published_catalogue(self):
        self.assertIn("17 paired 1M timing sessions; 11 storage-observed sessions", self.readme)
        self.assertIn("Latest successful paired run: #32 (workflow run ID 51978184350)", self.readme)
        self.assertNotIn("16 paired 1M timing sessions; 10 storage-observed sessions", self.readme)
        self.assertNotIn("Latest successful paired run: #31", self.readme)


if __name__ == "__main__":
    unittest.main()
