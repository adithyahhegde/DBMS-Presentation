import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PagesWorkflowStatusTests(unittest.TestCase):
    def test_deployment_is_a_separate_conditional_job(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn("  check-pages:", workflow)
        self.assertIn("  deploy:\n    needs: check-pages", workflow)
        self.assertIn("if: needs.check-pages.outputs.enabled == 'true'", workflow)
        self.assertIn("  pages-disabled:\n    needs: check-pages", workflow)
        self.assertIn("if: needs.check-pages.outputs.enabled == 'false'", workflow)

    def test_pages_404_is_reported_as_no_deployment(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn('echo "enabled=false" >> "$GITHUB_OUTPUT"', workflow)
        self.assertIn("## No deployment performed", workflow)
        self.assertIn("## Deployment skipped", workflow)
        self.assertIn("the deploy job was skipped.", workflow)
        self.assertNotIn("uses: actions/deploy-pages@v5\n        if:", workflow)

    def test_only_static_dashboard_assets_are_uploaded(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        for expected in (
            "cp index.html _site/index.html",
            "cp benchmark/live-client.js benchmark/recorded-results.js _site/benchmark/",
            "cp data/recorded-results.json _site/data/",
            "uses: actions/upload-pages-artifact@v5",
            "uses: actions/deploy-pages@v5",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, workflow)
