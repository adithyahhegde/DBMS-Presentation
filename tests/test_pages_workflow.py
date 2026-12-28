import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PagesWorkflowStatusTests(unittest.TestCase):
    def test_pages_enablement_is_bootstrapped_by_the_deploy_workflow(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn("  deploy:", workflow)
        self.assertIn("uses: actions/configure-pages@v6", workflow)
        self.assertIn("enablement: true", workflow)
        self.assertIn("uses: actions/deploy-pages@v5", workflow)
        self.assertNotIn("check-pages:", workflow)
        self.assertNotIn("pages-disabled:", workflow)

    def test_deployment_is_not_silently_skipped_when_pages_is_not_yet_enabled(self):
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn("enablement: true", workflow)
        self.assertIn("name: Deploy to GitHub Pages", workflow)
        self.assertNotIn("echo \"enabled=false\" >> \"$GITHUB_OUTPUT\"", workflow)
        self.assertNotIn("## No deployment performed", workflow)
        self.assertNotIn("## Deployment skipped", workflow)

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
