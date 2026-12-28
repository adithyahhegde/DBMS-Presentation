import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DashboardWorkflowDispatchContractTests(unittest.TestCase):
    def test_dashboard_dispatch_has_correlatable_unique_request_id(self):
        workflow = (ROOT / ".github/workflows/benchmark-integration.yml").read_text(encoding="utf-8")
        self.assertIn("run-name: DB Performance Lab · ${{ inputs.request_id || format('run-{0}', github.run_number) }}", workflow)
        self.assertIn("      request_id:", workflow)
        self.assertIn("required: true", workflow.split("      request_id:", 1)[1].split("permissions:", 1)[0])
        self.assertIn("type: string", workflow.split("      request_id:", 1)[1].split("permissions:", 1)[0])

    def test_dashboard_dispatch_preserves_safe_default_scale_and_real_databases(self):
        workflow = (ROOT / ".github/workflows/benchmark-integration.yml").read_text(encoding="utf-8")
        self.assertIn("default: \"1000000\"", workflow)
        self.assertIn("image: postgres:17", workflow)
        self.assertIn("image: mysql:8.4", workflow)
        self.assertIn("python scripts/run_ci_benchmark.py", workflow)
        self.assertIn("python scripts/summarize_ci_benchmark.py", workflow)

    def test_only_successful_one_million_row_runs_publish_the_catalogue(self):
        workflow = (ROOT / ".github/workflows/benchmark-integration.yml").read_text(encoding="utf-8")
        self.assertIn("if: success() && github.ref == 'refs/heads/main' && steps.scale.outputs.rows == '1000000'", workflow)
        publisher = (ROOT / "scripts/publish_ci_summary.sh").read_text(encoding="utf-8")
        self.assertIn("--manifest data/recorded-results.json", publisher)
