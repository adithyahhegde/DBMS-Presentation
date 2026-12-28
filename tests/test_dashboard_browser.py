import json
import threading
import unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *_args):
        pass


@unittest.skipIf(sync_playwright is None, "Install Playwright to run browser-level checks.")
class DashboardBrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        handler = partial(QuietHandler, directory=str(ROOT))
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        cls.server_thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.server_thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_port}"
        cls.playwright = sync_playwright().start()
        cls.browser = cls.playwright.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()
        cls.server.shutdown()
        cls.server.server_close()
        cls.server_thread.join(timeout=2)

    def setUp(self):
        self.page = self.browser.new_page(viewport={"width": 1365, "height": 900})

    def tearDown(self):
        self.page.close()

    def test_protected_real_benchmark_console_link_is_available(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        link = self.page.locator("#real-benchmark-console")
        self.assertTrue(link.is_visible())
        self.assertEqual(
            link.get_attribute("href"),
            "https://db-performance-lab-live-console-4b2v93.v2.appdeploy.ai/"
        )
        self.assertEqual(link.get_attribute("target"), "_blank")
        self.assertEqual(self.page.locator("#execution-mode").input_value(), "simulation")

    def test_simulation_renders_results_and_downloads_provenance_csv(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#run").click()
        self.assertIn("MODEL STATUS: COMPLETE", self.page.locator("#run-meta").inner_text())
        self.assertEqual(self.page.locator("#result-body tr").count(), 4)
        self.assertTrue(self.page.locator("#chart svg[role='img']").count())
        self.assertFalse(self.page.locator("#export-csv").is_hidden())
        with self.page.expect_download() as download_info:
            self.page.locator("#export-csv").click()
        download = download_info.value
        self.assertTrue(download.suggested_filename.endswith(".csv"))
        download_path = download.path()
        self.assertIsNotNone(download_path)
        content = Path(download_path).read_text(encoding="utf-8-sig")
        self.assertIn("illustrative_simulation", content)
        self.assertIn("illustrative_memory_estimate_mb", content)

    def test_switching_execution_mode_clears_stale_results(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#run").click()
        self.assertEqual(self.page.locator("#result-body tr").count(), 4)
        self.page.locator("#execution-mode").select_option("live")
        self.assertTrue(self.page.locator("#live-config").is_visible())
        self.assertIn("NO LIVE RUN YET", self.page.locator("#run-meta").inner_text())
        self.assertEqual(self.page.locator("#result-body tr").count(), 1)
        self.assertFalse(self.page.locator("#chart svg").count())
        self.assertTrue(self.page.locator("#export-csv").is_hidden())
        self.page.locator("#execution-mode").select_option("simulation")
        self.assertIn("NO RUN YET", self.page.locator("#run-meta").inner_text())
        self.assertEqual(self.page.locator("#result-body tr").count(), 1)

    def test_live_flow_uses_api_observations_and_exports_raw_rows(self):
        self.page.add_init_script("""
        window.__apiCalls = [];
        window.fetch = async (input, init = {}) => {
          const url = String(input);
          const method = String(init.method || "GET").toUpperCase();
          window.__apiCalls.push({url, method, body: init.body || null});
          const json = (value, status = 200) => new Response(JSON.stringify(value), {
            status, headers: {"Content-Type": "application/json"}
          });
          if (url.endsWith("/api/v1/health")) return json({status: "ok", max_scale_rows: 1000000});
          if (url.endsWith("/api/v1/engines")) return json({engines: [
            {engine: "postgresql", available_for_submission: true},
            {engine: "mysql", available_for_submission: true}
          ]});
          if (url.endsWith("/api/v1/benchmark-jobs") && method === "POST")
            return json({job_id: "browser-job-1", status: "queued"});
          if (url.endsWith("/api/v1/benchmark-jobs/browser-job-1"))
            return json({status: "completed", progress: {completed_engines: 2, engine_count: 2}});
          if (url.endsWith("/api/v1/benchmark-jobs/browser-job-1/results"))
            return json({status: "completed", result_type: "empirical_client_observation",
              job_id: "browser-job-1", measurements: [
                {engine: "postgresql", workload: "update", repetition: 1, duration_ms: "10", status: "completed"},
                {engine: "postgresql", workload: "update", repetition: 2, duration_ms: "12", status: "completed"},
                {engine: "postgresql", workload: "update", repetition: 3, duration_ms: "100", status: "completed"},
                {engine: "mysql", workload: "update", repetition: 1, duration_ms: "15", status: "completed"},
                {engine: "mysql", workload: "update", repetition: 2, duration_ms: "16", status: "completed"},
                {engine: "mysql", workload: "update", repetition: 3, duration_ms: "14", status: "completed"}
              ]});
          return json({detail: "Unexpected mocked API request"}, 404);
        };
        """)
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#execution-mode").select_option("live")
        self.page.locator("#api-url").fill(self.base_url)
        self.page.locator("#api-token").fill("browser-test-token")
        self.page.locator("#operation").select_option("write")
        self.page.locator("#write-operation").select_option("update")
        self.page.locator("#run").click()
        self.page.get_by_text("LIVE RUN COMPLETE").wait_for()
        self.assertEqual(self.page.locator("#result-body tr").count(), 2)
        self.assertIn("Not measured", self.page.locator("#result-body").inner_text())
        self.assertIn("40.667 ms", self.page.locator("#result-body").inner_text())
        self.assertIn("Withheld: CV > 10%", self.page.locator("#result-body").inner_text())
        self.assertIn("UPDATE", self.page.locator("#result-title").inner_text())
        request = self.page.evaluate("window.__apiCalls.find(x => x.method === 'POST')")
        payload = json.loads(request["body"])
        self.assertEqual(set(payload["engines"]), {"postgresql", "mysql"})
        self.assertEqual(payload["workloads"], ["update"])
        self.assertEqual(payload["repetitions"], 3)
        with self.page.expect_download() as download_info:
            self.page.locator("#export-csv").click()
        self.assertIn("raw-measurements", download_info.value.suggested_filename)
        self.assertTrue(self.page.locator("#run").is_enabled())


    def test_live_progress_displays_workload_and_repetition(self):
        self.page.add_init_script("""
        window.__progressPolls = 0;
        window.fetch = async (input, init = {}) => {
          const url = String(input);
          const json = (value, status = 200) => new Response(JSON.stringify(value), {
            status, headers: {"Content-Type": "application/json"}
          });
          if (url.endsWith("/api/v1/health")) return json({status: "ok", max_scale_rows: 1000000});
          if (url.endsWith("/api/v1/engines")) return json({engines: [
            {engine: "postgresql", available_for_submission: true},
            {engine: "mysql", available_for_submission: true}
          ]});
          if (url.endsWith("/api/v1/benchmark-jobs") && init.method === "POST")
            return json({job_id: "progress-browser-job", status: "queued"});
          if (url.endsWith("/api/v1/benchmark-jobs/progress-browser-job")) {
            window.__progressPolls += 1;
            if (window.__progressPolls === 1) return json({status: "running", progress: {
              engine: "postgresql", completed_engines: 0, engine_count: 2,
              workload: "select", workload_index: 1, workload_count: 1,
              phase: "measurement", repetition: 2, completed_measurements: 1,
              total_measurements: 3, percent: 50
            }});
            return json({status: "completed", progress: {completed_engines: 2, engine_count: 2}});
          }
          if (url.endsWith("/api/v1/benchmark-jobs/progress-browser-job/results"))
            return json({status: "completed", result_type: "empirical_client_observation",
              job_id: "progress-browser-job", measurements: [
                {engine: "postgresql", workload: "select", repetition: 1, duration_ms: "8.5", status: "completed"},
                {engine: "postgresql", workload: "select", repetition: 2, duration_ms: "9", status: "completed"},
                {engine: "postgresql", workload: "select", repetition: 3, duration_ms: "9.5", status: "completed"},
                {engine: "mysql", workload: "select", repetition: 1, duration_ms: "12", status: "completed"},
                {engine: "mysql", workload: "select", repetition: 2, duration_ms: "13", status: "completed"},
                {engine: "mysql", workload: "select", repetition: 3, duration_ms: "14", status: "completed"}
              ]});
          return json({detail: "Unexpected request"}, 404);
        };
        """)
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#execution-mode").select_option("live")
        self.page.locator("#api-url").fill(self.base_url)
        self.page.locator("#api-token").fill("browser-test-token")
        self.page.locator("#run").click()
        self.page.wait_for_function(
            "document.querySelector('#run-meta')?.textContent.includes('SELECT 1/1')"
        )
        self.assertIn("50%", self.page.locator("#run-meta").inner_text())
        self.assertIn("measured run 2", self.page.locator("#run").inner_text())
        self.page.get_by_text("LIVE RUN COMPLETE").wait_for()
        self.assertEqual(self.page.locator("#result-body tr").count(), 2)

    def test_live_api_scale_ceiling_blocks_submission_above_operator_limit(self):
        self.page.add_init_script("""
        window.__submittedJobs = 0;
        window.fetch = async (input, init = {}) => {
          const url = String(input);
          const json = (value, status = 200) => new Response(JSON.stringify(value), {
            status, headers: {"Content-Type": "application/json"}
          });
          if (url.endsWith("/api/v1/health"))
            return json({status: "ok", max_scale_rows: 1000000});
          if (url.endsWith("/api/v1/benchmark-jobs") && init.method === "POST") {
            window.__submittedJobs += 1;
            return json({job_id: "unexpected", status: "queued"}, 202);
          }
          return json({detail: "Unexpected request"}, 404);
        };
        """)
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#execution-mode").select_option("live")
        self.page.locator("#api-url").fill(self.base_url)
        self.page.locator("#api-token").fill("browser-test-token")
        self.page.locator("#dataset").select_option("3000000")
        self.page.locator("#run").click()
        self.page.wait_for_function("document.querySelector('#run-meta')?.textContent.includes('LIVE RUN FAILED')")
        self.assertIn("maximum of 1M rows", self.page.locator("#result-subtitle").inner_text())
        self.assertTrue(self.page.locator("#dataset option[value='3000000']").is_disabled())
        self.assertEqual(self.page.evaluate("window.__submittedJobs"), 0)

    def test_mobile_viewport_has_no_page_level_horizontal_overflow(self):
        self.page.set_viewport_size({"width": 375, "height": 812})
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        widths = self.page.evaluate("({body: document.body.scrollWidth, viewport: window.innerWidth})")
        self.assertLessEqual(widths["body"], widths["viewport"])


    def test_recorded_results_renders_validated_catalogue(self):
        # Use the repository's real validated catalogue shape. A hand-written
        # abbreviated fixture can pass a Node render test while failing the
        # browser's stricter empirical-provenance contract.
        catalogue = json.loads((ROOT / "data" / "recorded-results.json").read_text(encoding="utf-8"))
        self.page.route(
            "**/data/recorded-results.json",
            lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(catalogue)),
        )
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.get_by_text("Latest validated paired run").wait_for()
        self.assertEqual(self.page.locator("#recorded-body tr").count(), 6)
        body = self.page.locator("#recorded-body").inner_text()
        # The catalogue is newest-first. Assert its current per-engine CV
        # observations instead of pinning the browser test to an older run's
        # UPDATE value (which legitimately changes with each empirical run).
        latest = catalogue["runs"][0]
        self.assertTrue(latest.get("workflow_run_number"))
        self.assertIn(f"RUN #{latest['workflow_run_number']}", self.page.locator("#recorded-meta").inner_text())
        for workload in ("select", "join", "count", "sum", "insert", "update"):
            for engine in ("postgresql", "mysql"):
                cv = latest["workload_summary"][engine][workload]["coefficient_of_variation_pct"]
                self.assertIn(f"CV {cv:.2f}%", body)
        self.assertIn("Withheld · CV > 10%", body)
        self.assertIn("RUN #", self.page.locator("#recorded-meta").inner_text())
        self.assertIn("MiB", self.page.locator("#recorded-memory").inner_text())
        self.assertTrue(self.page.locator("#recorded-run-link").get_attribute("href").startswith(
            "https://github.com/adithyahhegde/DBMS-Presentation/actions/runs/"
        ))

    def test_latest_run_provenance_is_rendered_from_catalogue(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        details = self.page.locator(".recorded-provenance-details")
        details.locator("summary").click()
        provenance = self.page.locator("#recorded-provenance").inner_text()
        latest = json.loads((ROOT / "data" / "recorded-results.json").read_text(encoding="utf-8"))["runs"][0]
        self.assertIn(latest["source_revision"], provenance)
        self.assertIn(latest["engines"]["postgresql"]["version"], provenance)
        self.assertIn(latest["engines"]["mysql"]["version"], provenance)
        self.assertIn(latest["method"]["schema"], provenance)
        self.assertIn("measured repetitions", provenance)
        self.assertIn("entire engine benchmark batch", provenance)
        self.assertIn("max observed sample gap", provenance)
        self.assertIn(f"{latest['method']['write_rows']:,}", provenance)
        self.assertIn(f"{latest['engines']['postgresql']['batch_memory']['sample_count']} samples", provenance)
        self.assertIn(f"{latest['runner_profile']['logical_cpu_count']} logical CPUs", provenance)
        self.assertIn("runner root filesystem", provenance)

    def test_repository_catalogue_shows_cross_session_summary(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#recorded-session-meta").wait_for()
        catalogue = json.loads((ROOT / "data" / "recorded-results.json").read_text(encoding="utf-8"))
        expected_sessions = len(catalogue.get("runs", []))
        self.assertIn(f"{expected_sessions} INDEPENDENT SESSIONS", self.page.locator("#recorded-session-meta").inner_text())
        self.assertEqual(self.page.locator("#recorded-session-body tr").count(), 6)
        self.assertIn("SD", self.page.locator("#recorded-session-body").inner_text())
        self.assertIn("Run #6", self.page.locator("#recorded-memory-history").inner_text())
        self.assertIn("Run #8", self.page.locator("#recorded-memory-history").inner_text())
        self.assertIn("Run #12", self.page.locator("#recorded-memory-history").inner_text())
        history = self.page.locator("#recorded-memory-history").inner_text()
        self.assertIn("host root minimum free", history)
        self.assertIn("83.", history)
        self.assertNotIn("\\n", self.page.locator("body").inner_text())

    def test_independent_session_summary_exports_descriptive_csv(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#recorded-session-export").wait_for()
        button = self.page.locator("#recorded-session-export")
        self.assertFalse(button.is_hidden())
        with self.page.expect_download() as download_info:
            button.click()
        download = download_info.value
        self.assertEqual(download.suggested_filename, "db-performance-independent-sessions.csv")
        content = Path(download.path()).read_text(encoding="utf-8")
        self.assertIn("workload_summary,1000000,postgresql,select", content)
        self.assertIn("batch_memory,1000000,postgresql", content)
        self.assertIn("peak_batch_memory_bytes", content)
        self.assertIn("entire engine benchmark batch", content)
        self.assertIn("host_disk_headroom,1000000,postgresql", content)
        self.assertIn("host_disk_minimum_free_gib", content)
        self.assertIn("workflow_run_id", content)

    def test_recorded_raw_export_downloads_per_repetition_and_resource_records(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        button = self.page.locator("#recorded-raw-export")
        button.wait_for()
        self.assertFalse(button.is_hidden())
        with self.page.expect_download() as download_info:
            button.click()
        download = download_info.value
        self.assertEqual(download.suggested_filename, "db-performance-raw-recorded-observations.csv")
        content = Path(download.path()).read_text(encoding="utf-8-sig")
        self.assertIn("record_type,result_type,workflow_run_id", content)
        self.assertIn("measurement,empirical_client_observation", content)
        self.assertIn("repetition", content)
        self.assertIn("duration_ms", content)
        self.assertIn("batch_memory,empirical_resource_observation", content)
        self.assertIn("host_disk_headroom,empirical_resource_observation", content)

    def test_dashboard_exposes_four_categories_and_separate_write_statement(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        options = self.page.locator("#operation option").all_text_contents()
        self.assertEqual(len(options), 4)
        self.assertIn("Write operations", options[-1])
        self.assertTrue(self.page.locator("#write-config").is_hidden())
        self.page.locator("#operation").select_option("write")
        self.assertFalse(self.page.locator("#write-config").is_hidden())
        self.page.locator("#write-operation").select_option("update")
        self.page.locator("#run").click()
        self.assertIn("UPDATE / 1M rows", self.page.locator("#result-title").inner_text())

    def test_empty_recorded_results_stays_explicit(self):
        self.page.route("**/data/recorded-results.json",
                        lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps({
                            "schema_version": 1, "result_type": "empirical_client_observation_catalogue", "runs": []
                        })))
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.get_by_text("No validated runs have been published yet.").wait_for()
        self.assertIn("No recorded benchmark sessions", self.page.locator("#recorded-body").inner_text())
        self.assertTrue(self.page.locator("#recorded-run-link").is_hidden())

    def test_repository_catalogue_loads_its_current_state(self):
        self.page.goto(self.base_url, wait_until="domcontentloaded")
        self.page.locator("#recorded-status").wait_for()
        self.assertNotIn("could not be loaded", self.page.locator("#recorded-status").inner_text())
        if self.page.locator("#recorded-body tr").count() == 6:
            self.assertIn("RUN #", self.page.locator("#recorded-meta").inner_text())
        else:
            self.assertIn("No recorded benchmark sessions", self.page.locator("#recorded-body").inner_text())

if __name__ == "__main__":
    unittest.main()
