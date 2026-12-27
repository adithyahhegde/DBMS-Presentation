import json, tempfile, unittest
from pathlib import Path
from scripts.publish_ci_summary import publish


class PublishSummaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.summary = self.root / "paired-summary.json"
        self.manifest = self.root / "data" / "recorded-results.json"
        engines = {}
        workload_summary = {}
        for engine in ("mysql", "postgresql"):
            engines[engine] = {
                "batch_memory": {"metric": "peak_database_container_memory_bytes", "peak_usage_bytes": 4096, "container_memory_limit_bytes": 8000000, "sample_count": 10, "sample_interval_seconds": 1.0, "sampling_quality": {"sample_count": 10, "requested_interval_seconds": 1.0, "observed_span_seconds": 9.0, "minimum_observed_gap_seconds": 0.9, "maximum_observed_gap_seconds": 1.1}, "peak_definition": "maximum observed Docker stats sample; transient peaks between samples may be missed", "scope": "entire engine benchmark batch; not attributable to an individual SQL statement", "source": "docker stats .MemUsage on a Linux GitHub-hosted runner; Docker CLI memory usage subtracts cache"},
                "host_disk_observation": {"metric": "host_root_filesystem_free_bytes", "scope": "runner root filesystem; shared host capacity",
                    "total_bytes_at_start": 10000, "free_bytes_at_start": 8000, "minimum_free_bytes_observed": 7000,
                    "free_bytes_at_end": 7500, "sample_count": 10, "sample_interval_seconds": 1.0},
                "database_storage_observation": {"metric": "database_data_volume_bytes", "scope": "database data mount at batch boundaries",
                    "source": "du -sb and docker inspect", "engine": engine,
                    "data_directory": "/var/lib/mysql" if engine == "mysql" else "/var/lib/postgresql/data",
                    "mount_type": "volume", "measurement_boundary": "before and after engine batch",
                    "sampling_method": "two boundary snapshots only; not a peak or time-series measurement",
                    "volume_bytes_at_start": 100, "volume_bytes_at_end": 900, "volume_growth_bytes": 800,
                    "container_writable_layer_bytes_at_start": 20, "container_writable_layer_bytes_at_end": 35,
                    "container_writable_layer_growth_bytes": 15}
            }
            workload_summary[engine] = {w: {"mean_ms": 10.0, "result_validation": ([{"repetition": i, "passed": True, "sum_non_null": True, "sum_cents": 12345, "expected_sum_match": True} for i in (1, 2, 3)] if w == "sum" else [{"repetition": i, "passed": True} for i in (1, 2, 3)])} for w in ("select", "join", "count", "sum", "insert", "update")}
        self.data = {"record_type": "paired_run_summary", "result_type": "empirical_client_observation_summary",
            "workflow_run_id": "123", "workflow_run_number": 7, "source_revision": "abc123",
            "scale_rows": 1_000_000, "claim_boundary": "descriptive", "method": {"repetitions": 3, "sum_validation_mode": "prepared_dataset_oracle", "expected_sum_cents": 12345},
            "runner_profile": {
                "provider": "GitHub-hosted Actions runner", "os": "Linux test", "architecture": "x86_64",
                "logical_cpu_count": 4, "host_memory_mib": 16000,
                "runner_image_os": "ubuntu24", "runner_image_version": "20261201.1",
                "workspace_filesystem_total_bytes": 14000000000, "root_filesystem_total_bytes": 10000,
                "container_limits": {"cpu_limit_cores": 2.0, "memory_limit_bytes": 8000000}
            },
            "engines": engines, "workload_summary": workload_summary, "paired_descriptive_comparison": []}
        self.summary.write_text(json.dumps(self.data))

    def tearDown(self):
        self.tmp.cleanup()

    def test_publishes_validated_empirical_record(self):
        result = publish(self.summary, self.manifest, "https://github.com/a/b/actions/runs/123", "https://github.com/a/b/actions/runs/123")
        self.assertEqual(len(result["runs"]), 1)
        self.assertEqual(result["runs"][0]["workflow_run_id"], "123")
        self.assertEqual(json.loads(self.manifest.read_text())["result_type"], "empirical_client_observation_catalogue")

    def test_exact_duplicate_publication_is_idempotent(self):
        first = publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")
        before = self.manifest.read_text()
        second = publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")
        self.assertEqual(second, first)
        self.assertEqual(self.manifest.read_text(), before)

    def test_conflicting_duplicate_run_is_rejected(self):
        publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")
        self.data["workload_summary"]["mysql"]["select"]["mean_ms"] = 99.0
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "conflicting data"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_publication_script_refreshes_catalogue_before_merging(self):
        script = (Path(__file__).resolve().parents[1] / "scripts" / "publish_ci_summary.sh").read_text()
        self.assertLess(script.index('git fetch origin "$branch"'), script.index('git reset --hard "origin/$branch"'))
        self.assertLess(script.index('git reset --hard "origin/$branch"'), script.index("python scripts/publish_ci_summary.py"))
        self.assertIn("for attempt in 1 2 3", script)
        self.assertIn('git push origin "HEAD:$branch"', script)

    def test_rejects_incomplete_or_non_empirical_summary(self):
        self.data["result_type"] = "illustrative_simulation"
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Only validated empirical"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_inconsistent_database_storage_observation(self):
        self.data["engines"]["mysql"]["database_storage_observation"]["volume_growth_bytes"] = 700
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Inconsistent database volume growth"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_invalid_host_disk_observation(self):
        self.data["engines"]["mysql"]["host_disk_observation"]["minimum_free_bytes_observed"] = 9000
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "outside filesystem capacity"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_invalid_host_disk_scope(self):
        self.data["engines"]["mysql"]["host_disk_observation"]["scope"] = "database container only"
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "scope or sample interval"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_missing_workload_and_memory(self):
        del self.data["workload_summary"]["mysql"]["sum"]
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Incomplete workload"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_keeps_only_twenty_newest_records(self):
        self.manifest.parent.mkdir(parents=True, exist_ok=True)
        self.manifest.write_text(json.dumps({"schema_version": 1, "runs": [{"workflow_run_id": str(i)} for i in range(30)]}))
        result = publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")
        self.assertEqual(len(result["runs"]), 20)
        self.assertEqual(result["runs"][0]["workflow_run_id"], "123")


    def test_rejects_inconsistent_prepared_sum_oracle_evidence(self):
        self.data["workload_summary"]["mysql"]["sum"]["result_validation"][1]["sum_cents"] = 12344
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Prepared SUM oracle evidence"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_missing_per_repetition_result_validation(self):
        del self.data["workload_summary"]["mysql"]["select"]["result_validation"]
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Missing or failed per-repetition result validation"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_failed_per_repetition_result_validation(self):
        self.data["workload_summary"]["postgresql"]["update"]["result_validation"][1]["passed"] = False
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Missing or failed per-repetition result validation"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_missing_memory_sampling_quality(self):
        self.data["engines"]["mysql"]["batch_memory"].pop("sampling_quality")
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "sampling quality"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_batch_memory_limit_that_disagrees_with_runner_profile(self):
        self.data["engines"]["mysql"]["batch_memory"]["container_memory_limit_bytes"] = 7000000
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "disagrees with the normalized runner profile"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_batch_memory_peak_above_container_limit(self):
        self.data["engines"]["postgresql"]["batch_memory"]["peak_usage_bytes"] = 8000001
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "exceeds the database-container limit"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_batch_memory_scope_that_implies_per_statement_attribution(self):
        self.data["engines"]["mysql"]["batch_memory"]["scope"] = "individual SQL statement"
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "scope is missing or overstated"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_memory_peak_claim_without_sampling_caveat(self):
        self.data["engines"]["postgresql"]["batch_memory"]["peak_definition"] = "absolute peak"
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "peak definition"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_memory_sample_count_disagreement(self):
        self.data["engines"]["mysql"]["batch_memory"]["sampling_quality"]["sample_count"] = 9
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "sample count disagrees"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_impossible_memory_sample_cadence(self):
        memory = self.data["engines"]["postgresql"]["batch_memory"]
        memory["sample_count"] = 20
        memory["sampling_quality"]["sample_count"] = 20
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "cannot describe the same observation sequence"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_rejects_non_integer_memory_quality_sample_count(self):
        self.data["engines"]["mysql"]["batch_memory"]["sampling_quality"]["sample_count"] = 10.0
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "sample count disagrees"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

    def test_publishes_runner_profile_for_environment_comparison(self):
        result = publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")
        self.assertEqual(result["runs"][0]["runner_profile"]["runner_image_version"], "20261201.1")

    def test_rejects_missing_runner_profile(self):
        self.data.pop("runner_profile")
        self.summary.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError, "Missing normalized runner profile"):
            publish(self.summary, self.manifest, "https://example.test/run", "https://example.test/artifact")

if __name__ == "__main__":
    unittest.main()
