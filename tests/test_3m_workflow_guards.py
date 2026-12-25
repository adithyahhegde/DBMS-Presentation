import unittest
from pathlib import Path


class ThreeMillionWorkflowGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workflow = Path(".github/workflows/benchmark-integration.yml").read_text(encoding="utf-8")

    def test_combined_live_guard_runs_before_first_engine_preparation(self):
        guard = 'python scripts/guard_scale_trial.py --preflight results/scale-feasibility-3m.json --remaining-engines "$FIRST_ENGINE" "$SECOND_ENGINE" --output results/scale-guard-before-first.json'
        self.assertIn(guard, self.workflow)
        self.assertLess(self.workflow.index(guard), self.workflow.index('run_engine "$FIRST_ENGINE"'))

    def test_second_live_guard_runs_after_first_engine_and_before_second(self):
        guard = 'python scripts/guard_scale_trial.py --preflight results/scale-feasibility-3m.json --remaining-engines "$SECOND_ENGINE" --output results/scale-guard-before-second.json'
        self.assertIn(guard, self.workflow)
        self.assertLess(self.workflow.index('run_engine "$FIRST_ENGINE"'), self.workflow.index(guard))
        self.assertLess(self.workflow.index(guard), self.workflow.index('run_engine "$SECOND_ENGINE"'))

    def test_guard_reports_are_written_to_uploaded_results_directory(self):
        self.assertIn("results/scale-guard-before-first.json", self.workflow)
        self.assertIn("results/scale-guard-before-second.json", self.workflow)
        self.assertIn("path: results/", self.workflow)

    def test_benchmark_runs_queue_without_cancelling_active_runs(self):
        self.assertIn("  cancel-in-progress: false\\n  queue: max", self.workflow)

    def test_automatic_runs_remain_one_million(self):
        self.assertIn("github.event_name == 'workflow_dispatch' && inputs.scale || '1000000'", self.workflow)

    def test_five_million_is_not_an_execution_choice(self):
        self.assertIn('options:\n          - "1000000"\n          - "3000000"', self.workflow)
        self.assertNotIn('          - "5000000"', self.workflow)


if __name__ == "__main__":
    unittest.main()
