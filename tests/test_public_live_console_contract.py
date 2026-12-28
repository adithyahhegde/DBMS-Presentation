import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PublicLiveConsoleContractTests(unittest.TestCase):
    def test_backend_is_public_but_keeps_server_side_github_secret(self):
        backend = (ROOT / "appdeploy-live-console/backend/index.ts").read_text(encoding="utf-8")
        self.assertNotIn("requireAuth", backend)
        self.assertIn('secrets.readSecret("GITHUB_ACTIONS_TOKEN")', backend)
        self.assertIn("WORKFLOW_ID = 466785241", backend)
        self.assertIn("Only the validated 1M-row benchmark is enabled", backend)

    def test_public_trigger_is_single_run_and_rate_limited(self):
        backend = (ROOT / "appdeploy-live-console/backend/index.ts").read_text(encoding="utf-8")
        self.assertIn("GLOBAL_COOLDOWN_MS = 5 * 60 * 1000", backend)
        self.assertIn("return json(result,429)", backend)
        self.assertIn("Another benchmark request was accepted", backend)
        self.assertIn("Another user started a benchmark at the same time", backend)

    def test_frontend_has_no_sign_in_dependency(self):
        frontend = (ROOT / "appdeploy-live-console/src/main.ts").read_text(encoding="utf-8")
        self.assertIn('import { api } from "@appdeploy/client";', frontend)
        self.assertNotIn("auth.", frontend)
        self.assertNotIn("sign-in", frontend.lower())
        self.assertIn("void restoreRun();", frontend)
        self.assertIn("Run benchmark", frontend)

    def test_qa_covers_public_launch_and_cooldown(self):
        tests = json.loads((ROOT / "appdeploy-live-console/tests/tests.json").read_text(encoding="utf-8"))
        names = " ".join(test["name"].lower() for test in tests)
        self.assertIn("without sign-in", names)
        self.assertIn("global benchmark cooldown", names)


    def test_raw_export_includes_timing_memory_and_run_provenance(self):
        frontend = (ROOT / "appdeploy-live-console/src/main.ts").read_text(encoding="utf-8")
        self.assertIn('"batch_memory_observation"', frontend)
        self.assertIn('"peak_container_memory"', frontend)
        self.assertIn('"client_observed_duration"', frontend)
        self.assertIn('"source_revision"', frontend)
        self.assertIn('"measurement_scope"', frontend)
        self.assertIn("run.method.memory_scope", frontend) if "run.method.memory_scope" in frontend else self.assertIn("memory.scope", frontend)
        self.assertIn("Export raw results CSV", frontend)

    def test_documentation_has_one_consistent_public_access_contract(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        console_readme = (ROOT / "appdeploy-live-console/README.md").read_text(encoding="utf-8")
        self.assertNotIn("Protected live benchmark console", readme)
        self.assertIn("repository source is designed to open without sign-in", readme)
        self.assertIn("five-minute cooldown", readme)
        self.assertIn("no AppDeploy sign-in is required", console_readme)
        self.assertIn("GITHUB_ACTIONS_TOKEN", console_readme)
        self.assertIn("five-minute global cooldown", console_readme)
        self.assertIn("Production is not synchronized with this source", console_readme)
        self.assertIn("production URL therefore remains protected", console_readme)

    def test_all_github_nonterminal_workflow_states_block_new_dispatch(self):
        backend = (ROOT / "appdeploy-live-console/backend/index.ts").read_text(encoding="utf-8")
        match = re.search(r'const ACTIVE_RUN_STATUSES = new Set\(\[(.*?)\]\);', backend, re.S)
        self.assertIsNotNone(match, "backend must declare the complete nonterminal run-state set")
        statuses = set(re.findall(r'"([^"]+)"', match.group(1)))
        self.assertTrue(
            {"dispatching", "requested", "waiting", "pending", "queued", "in_progress"}.issubset(statuses),
            f"missing active workflow states: {statuses}",
        )
        self.assertIn("return ACTIVE_RUN_STATUSES.has(status);", backend)

        frontend = (ROOT / "appdeploy-live-console/src/main.ts").read_text(encoding="utf-8")
        for status in ("requested", "waiting", "pending", "queued", "dispatching"):
            self.assertIn('"' + status + '"', frontend)
        self.assertIn("Benchmark awaiting runner", frontend)
        self.assertIn('["queued","dispatching","requested","waiting","pending"].includes(status)', frontend)
        self.assertIn("another benchmark cannot be dispatched yet", frontend)

    def test_appdeploy_qa_covers_a_waiting_workflow(self):
        tests = json.loads((ROOT / "appdeploy-live-console/tests/tests.json").read_text(encoding="utf-8"))
        waiting = [test for test in tests if test["name"] == "Keep a waiting GitHub workflow active"]
        self.assertEqual(len(waiting), 1)
        self.assertIn("waiting", json.dumps(waiting[0]).lower())
        self.assertIn("no second workflow is dispatched", waiting[0]["expected"].lower())

    def test_design_record_discloses_stale_protected_production_snapshot(self):
        design = (ROOT / "DESIGN.md").read_text(encoding="utf-8")
        self.assertIn("production snapshot remains stale and protected", design)
        self.assertIn("production secret inventory has no `GITHUB_ACTIONS_TOKEN`", design)
        self.assertIn("anonymous live dispatch and result retrieval are not currently available", design)
        self.assertIn("GitHub `requested`, `waiting`, `pending`, `queued` and `in_progress`", design)

if __name__ == "__main__":
    unittest.main()
