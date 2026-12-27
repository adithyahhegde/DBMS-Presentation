import csv, json, tempfile, unittest
from pathlib import Path
from scripts.summarize_ci_benchmark import summarize


class PairedSummaryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.directory = Path(self.tmp.name)
        self.make_pair()

    def tearDown(self):
        self.tmp.cleanup()

    def make_pair(self):
        for engine in ("mysql", "postgresql"):
            stem = f"{engine}-1m"
            metadata = {
                "record_type": "run_metadata", "result_type": "empirical_client_observation",
                "run_id": f"{engine}-run", "created_at": "2026-12-24T00:00:00+00:00",
                "spec_version": "1.2", "engine": engine, "engine_version": "test-version",
                "driver_version": "test-driver", "scale_rows": 1_000_000,
                "table_row_counts": {"customer": 5000, "sales_order": 1_000_000, "write_probe_baseline": 10000},
                "workloads": ["select", "join", "count", "sum", "insert", "update"],
                "repetitions": 3, "write_rows": 10000, "warmup_repetitions": 1, "expected_sum_cents": 12345, "sum_validation_mode": "prepared_dataset_oracle",
                "timing_boundary": "client-observed test boundary", "cache_policy": "not controlled",
                "source_revision": "abc123", "workflow_run_id": "42", "workflow_run_number": "5",
                "workflow_run_attempt": "1", "engine_order": "mysql,postgresql",
                "hosted_runner": {
                    "provider": "GitHub-hosted Actions runner", "os": "Linux test", "architecture": "x86_64",
                    "logical_cpu_count": 4, "host_memory_total_bytes": 16777216000,
                    "runner_image_os": "ubuntu24", "runner_image_version": "20261201.1",
                    "workspace_filesystem_total_bytes": 14000000000, "root_filesystem_total_bytes": 10000,
                    "container_limits": {"cpu_limit_cores": 2.0, "memory_limit_bytes": 8000000}
                },
                "memory_measurement": {"metric": "peak_database_container_memory_bytes", "peak_usage_bytes": 1000,
                    "container_memory_limit_bytes": 8_000_000, "sample_count": 3,
                    "scope": "entire engine benchmark batch: data preparation and queries"},
                "host_disk_observation": {"metric": "host_root_filesystem_free_bytes",
                    "scope": "runner root filesystem; shared host capacity", "sample_interval_seconds": 1.0,
                    "sample_count": 3, "total_bytes_at_start": 10000, "free_bytes_at_start": 8000,
                    "minimum_free_bytes_observed": 7000, "free_bytes_at_end": 7500},
                "database_storage_observation": {"metric": "database_data_volume_bytes", "scope": "database data mount at batch boundaries",
                    "source": "du -sb and docker inspect", "engine": engine,
                    "data_directory": "/var/lib/mysql" if engine == "mysql" else "/var/lib/postgresql/data",
                    "mount_type": "volume", "measurement_boundary": "before and after engine batch",
                    "sampling_method": "two boundary snapshots only; not a peak or time-series measurement",
                    "volume_bytes_at_start": 100, "volume_bytes_at_end": 900, "volume_growth_bytes": 800,
                    "container_writable_layer_bytes_at_start": 20, "container_writable_layer_bytes_at_end": 35,
                    "container_writable_layer_growth_bytes": 15}
            }
            (self.directory / f"{stem}.metadata.json").write_text(json.dumps(metadata))
            resources = {"engine": engine, "scale_rows": 1_000_000,
                "metric": "peak_database_container_memory_bytes", "peak_usage_bytes": 1000,
                "sample_count": 3, "scope": "entire engine benchmark batch", "host_disk_observation": metadata["host_disk_observation"],
                "database_storage_observation": metadata["database_storage_observation"]}
            (self.directory / f"{stem}.resources.json").write_text(json.dumps(resources))
            with (self.directory / f"{stem}.csv").open("w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=["workload", "repetition", "duration_ms", "record_type", "result_type", "run_id", "engine", "scale_rows", "status", "timing_boundary", "result_validation"])
                writer.writeheader()
                for index, workload in enumerate(metadata["workloads"], 1):
                    for repetition, duration in enumerate((index * 10, index * 10 + 1, index * 10 + 2), 1):
                        evidence = {"passed": True, "repetition": repetition}
                        if workload in ("select", "join"):
                            evidence.update({"rows_fetched": 1_000_000, "expected_rows_match": True})
                        elif workload == "count":
                            evidence.update({"count_result": 1_000_000, "expected_rows_match": True})
                        elif workload == "sum":
                            evidence.update({"sum_non_null": True, "sum_cents": 12345, "expected_sum_match": True})
                        else:
                            evidence["verified_write_rows"] = 10000
                        writer.writerow({"workload": workload, "repetition": repetition, "duration_ms": duration * (1 if engine == "postgresql" else 2),
                            "record_type": "measurement", "result_type": "empirical_client_observation", "run_id": metadata["run_id"],
                            "engine": engine, "scale_rows": 1_000_000, "status": "completed", "timing_boundary": metadata["timing_boundary"], "result_validation": json.dumps(evidence)})

    def test_rejects_different_preparation_oracles_between_engines(self):
        # Keep PostgreSQL's own SUM evidence internally valid so the paired
        # metadata comparison, rather than row-level validation, is exercised.
        path = self.directory / "postgresql-1m.metadata.json"
        metadata = json.loads(path.read_text(encoding="utf-8"))
        metadata["expected_sum_cents"] = 12346
        path.write_text(json.dumps(metadata), encoding="utf-8")

        csv_path = self.directory / "postgresql-1m.csv"
        with csv_path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
            fields = list(rows[0])
        for row in rows:
            if row["workload"] == "sum":
                evidence = json.loads(row["result_validation"])
                evidence["sum_cents"] = 12346
                row["result_validation"] = json.dumps(evidence)
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

        with self.assertRaisesRegex(ValueError, "Paired runs disagree on expected_sum_cents"):
            summarize(self.directory, 1_000_000)

    def test_rejects_sum_validation_mode_that_disagrees_with_oracle_presence(self):
        for engine in ("mysql", "postgresql"):
            path = self.directory / f"{engine}-1m.metadata.json"
            metadata = json.loads(path.read_text(encoding="utf-8"))
            metadata["sum_validation_mode"] = "external_dataset_non_null_only"
            path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "SUM validation mode does not match"):
            summarize(self.directory, 1_000_000)

    def test_rejects_sum_mismatch_against_preparation_oracle(self):
        path = self.directory / "mysql-1m.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
            fields = list(rows[0])
        target = next(row for row in rows if row["workload"] == "sum" and row["repetition"] == "2")
        evidence = json.loads(target["result_validation"])
        evidence["sum_cents"] = 12344
        target["result_validation"] = json.dumps(evidence)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "result validation evidence"):
            summarize(self.directory, 1_000_000)

    def test_rejects_validation_evidence_from_a_different_repetition(self):
        path = self.directory / "mysql-1m.csv"
        with path.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
            fields = list(rows[0])
        target = next(row for row in rows if row["workload"] == "select" and row["repetition"] == "2")
        evidence = json.loads(target["result_validation"])
        evidence["repetition"] = 1
        target["result_validation"] = json.dumps(evidence)
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "repetition does not match"):
            summarize(self.directory, 1_000_000)

    def test_rejects_zero_write_batch_metadata(self):
        path = self.directory / "mysql-1m.metadata.json"
        metadata = json.loads(path.read_text(encoding="utf-8"))
        metadata["write_rows"] = 0
        metadata["table_row_counts"]["write_probe_baseline"] = 0
        path.write_text(json.dumps(metadata), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "write batch size must be a positive integer"):
            summarize(self.directory, 1_000_000)

    def test_summarizes_exact_paired_measurements(self):
        summary, rows = summarize(self.directory, 1_000_000)
        self.assertEqual(len(rows), 12)
        self.assertEqual(len(summary["paired_descriptive_comparison"]), 6)
        self.assertEqual(summary["paired_descriptive_comparison"][0]["lower_mean_engine_for_this_run_only"], "postgresql")
        self.assertNotIn("overall_winner", summary)
        self.assertEqual(summary["runner_profile"]["runner_image_version"], "20261201.1")
        self.assertEqual(summary["runner_profile"]["host_memory_mib"], 16000)

    def test_rejects_missing_repetition(self):
        path = self.directory / "mysql-1m.csv"
        lines = path.read_text().splitlines()
        path.write_text("\n".join(lines[:-1]) + "\n")
        with self.assertRaisesRegex(ValueError, "expected 18"):
            summarize(self.directory, 1_000_000)

    def test_rejects_non_completed_measurement(self):
        path = self.directory / "mysql-1m.csv"
        text = path.read_text().replace(",completed,", ",failed,", 1)
        path.write_text(text)
        with self.assertRaisesRegex(ValueError, "non-completed"):
            summarize(self.directory, 1_000_000)

    def test_rejects_engine_provenance_mismatch(self):
        path = self.directory / "postgresql-1m.metadata.json"
        data = json.loads(path.read_text())
        data["source_revision"] = "different"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "source_revision"):
            summarize(self.directory, 1_000_000)

    def test_preserves_database_storage_observation_in_paired_summary(self):
        summary, _ = summarize(self.directory, 1_000_000)
        self.assertEqual(summary["engines"]["mysql"]["database_storage_observation"]["volume_growth_bytes"], 800)

    def test_rejects_database_storage_resource_mismatch(self):
        path = self.directory / "mysql-1m.resources.json"
        data = json.loads(path.read_text())
        data["database_storage_observation"]["volume_growth_bytes"] = 700
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "database storage observation does not match"):
            summarize(self.directory, 1_000_000)

    def test_rejects_inconsistent_database_volume_growth(self):
        path = self.directory / "mysql-1m.metadata.json"
        data = json.loads(path.read_text())
        data["database_storage_observation"]["volume_growth_bytes"] = 700
        path.write_text(json.dumps(data))
        path.with_name("mysql-1m.resources.json").write_text(json.dumps({
            **json.loads(path.with_name("mysql-1m.resources.json").read_text()),
            "database_storage_observation": data["database_storage_observation"]
        }))
        with self.assertRaisesRegex(ValueError, "volume growth"):
            summarize(self.directory, 1_000_000)

    def test_preserves_host_disk_observation_in_paired_summary(self):
        summary, _ = summarize(self.directory, 1_000_000)
        self.assertEqual(summary["engines"]["mysql"]["host_disk_observation"]["minimum_free_bytes_observed"], 7000)

    def test_rejects_host_disk_resource_metadata_mismatch(self):
        path = self.directory / "mysql-1m.resources.json"
        data = json.loads(path.read_text())
        data["host_disk_observation"]["minimum_free_bytes_observed"] = 6000
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "host disk observation does not match"):
            summarize(self.directory, 1_000_000)

    def test_rejects_host_disk_minimum_above_boundary(self):
        path = self.directory / "mysql-1m.metadata.json"
        data = json.loads(path.read_text())
        data["host_disk_observation"]["minimum_free_bytes_observed"] = 9000
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "minimum host disk"):
            summarize(self.directory, 1_000_000)

    def test_rejects_memory_metadata_mismatch(self):
        path = self.directory / "mysql-1m.resources.json"
        data = json.loads(path.read_text())
        data["peak_usage_bytes"] = 2000
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "resource summary"):
            summarize(self.directory, 1_000_000)

    def test_rejects_runner_image_mismatch_between_engine_batches(self):
        path = self.directory / "postgresql-1m.metadata.json"
        data = json.loads(path.read_text())
        data["hosted_runner"]["runner_image_version"] = "different-image"
        path.write_text(json.dumps(data))
        with self.assertRaisesRegex(ValueError, "runner environment profile"):
            summarize(self.directory, 1_000_000)

if __name__ == "__main__":
    unittest.main()
