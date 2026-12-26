import json
import unittest
from pathlib import Path

from scripts.assess_scale_feasibility import assess_catalogue


def make_run(run_id, growth_pg=400_000_000, growth_mysql=180_000_000,
             total=14_000_000_000, free=10_000_000_000):
    engines = {}
    for engine, growth, directory, version in (
        ("postgresql", growth_pg, "/var/lib/postgresql/data", "17.12"),
        ("mysql", growth_mysql, "/var/lib/mysql", "8.4.13"),
    ):
        layer_start = 20_480
        layer_end = 20_480
        engines[engine] = {
            "version": version,
            "database_storage_observation": {
                "metric": "database_data_volume_bytes",
                "engine": engine,
                "data_directory": directory,
                "mount_type": "volume",
                "sampling_method": "two boundary snapshots only; not a peak or time-series measurement",
                "measurement_boundary": "immediately before data preparation and immediately after all benchmark workloads",
                "source": "sudo du -sb of exact Docker mount source; Docker SizeRw for container writable layer",
                "volume_bytes_at_start": 20_000_000,
                "volume_bytes_at_end": 20_000_000 + growth,
                "volume_growth_bytes": growth,
                "container_writable_layer_bytes_at_start": layer_start,
                "container_writable_layer_bytes_at_end": layer_end,
                "container_writable_layer_growth_bytes": layer_end - layer_start,
            },
            "host_disk_observation": {
                "metric": "host_root_filesystem_free_bytes",
                "scope": "runner root filesystem; shared host capacity, not attributable to either database container or its writable layer",
                "sample_count": 10,
                "sample_interval_seconds": 1.0,
                "total_bytes_at_start": total,
                "free_bytes_at_start": free,
                "minimum_free_bytes_observed": free - 100_000_000,
                "free_bytes_at_end": free - 50_000_000,
            },
        }
    return {
        "workflow_run_id": str(run_id),
        "source_revision": "a" * 40,
        "runner_profile": {
            "provider": "GitHub-hosted Actions runner", "os": "Linux-7.0.0-test", "architecture": "x86_64",
            "logical_cpu_count": 4, "host_memory_mib": 15983,
            "runner_image_os": "ubuntu26", "runner_image_version": "20261214.36.1",
            "workspace_filesystem_total_bytes": total, "root_filesystem_total_bytes": total,
            "container_limits": {"cpu_limit_cores": 2.0, "memory_limit_bytes": 8_589_934_592},
        },
        "scale_rows": 1_000_000,
        "method": {
            "schema": "customer/sales_order/write_probe",
            "timing_boundary": "client fetch and commit",
            "repetitions": 3,
            "warmups": 1,
        },
        "engines": engines,
    }


class ScaleFeasibilityTests(unittest.TestCase):
    def test_current_one_storage_session_is_blocked(self):
        report = assess_catalogue({"runs": [make_run("16")]}, 3_000_000)
        self.assertEqual(report["decision"], "blocked")
        self.assertEqual(report["independent_storage_sessions"], 1)
        self.assertTrue(any("3 are required" in item for item in report["blockers"]))

    def test_three_consistent_sessions_can_be_eligible_for_manual_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "eligible_for_manual_trial_review")
        self.assertEqual(report["screening_projection"]["projected_additional_combined_volume_bytes"], 1_160_000_000)
        self.assertIn("never starts a benchmark", report["claim_boundary"])

    def test_large_root_filesystem_uses_observed_free_space_not_documented_ssd_capacity(self):
        runs = [make_run("16", total=154_993_672_192, free=89_000_000_000),
                make_run("17", total=154_993_672_192, free=89_000_000_000),
                make_run("18", total=154_993_672_192, free=89_000_000_000)]
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "eligible_for_manual_trial_review")
        self.assertEqual(report["screening_projection"]["conservative_free_space_basis_bytes"], 88_900_000_000)
        self.assertEqual(report["screening_projection"]["safety_reserve_bytes"], 4_200_000_000)
        self.assertNotIn("documented_runner_free_space_guarantee_bytes", report["screening_projection"])

    def test_low_historical_observed_free_space_blocks_after_fixed_reserve(self):
        runs = [make_run("16", total=154_993_672_192, free=5_000_000_000),
                make_run("17", total=154_993_672_192, free=5_000_000_000),
                make_run("18", total=154_993_672_192, free=5_000_000_000)]
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["screening_projection"]["conservative_free_space_basis_bytes"], 4_900_000_000)
        self.assertEqual(report["screening_projection"]["safety_reserve_bytes"], 4_200_000_000)
        self.assertEqual(report["decision"], "blocked")
        self.assertTrue(any("safety reserve" in blocker for blocker in report["blockers"]))

    def test_missing_engine_storage_observation_does_not_count(self):
        run = make_run("16")
        del run["engines"]["mysql"]["database_storage_observation"]
        report = assess_catalogue({"runs": [run, make_run("17"), make_run("18")]}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)
        self.assertEqual(report["decision"], "blocked")

    def test_duplicate_workflow_ids_are_all_excluded(self):
        first = make_run("16")
        first["engines"]["mysql"].pop("database_storage_observation")
        report = assess_catalogue({"runs": [first, make_run("16"), make_run("18")]}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 1)
        self.assertEqual(report["excluded_duplicate_workflow_ids"], ["16"])
        self.assertEqual(report["decision"], "blocked")

    def test_five_million_projection_is_larger_than_three_million(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        three = assess_catalogue({"runs": runs}, 3_000_000)
        five = assess_catalogue({"runs": runs}, 5_000_000)
        self.assertGreater(
            five["screening_projection"]["projected_additional_combined_volume_bytes"],
            three["screening_projection"]["projected_additional_combined_volume_bytes"],
        )

    def test_missing_engine_version_blocks_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[1]["engines"]["mysql"]["version"] = ""
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "blocked")
        self.assertEqual(report["independent_storage_sessions"], 2)
        self.assertTrue(any("2 independent 1M sessions" in item for item in report["blockers"]))


    def test_different_engine_versions_across_sessions_block_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[2]["engines"]["mysql"]["version"] = "8.4.14"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertGreaterEqual(report["independent_storage_sessions"], 3)
        self.assertEqual(report["decision"], "blocked")
        self.assertTrue(any("mysql: exact engine version is missing or differs" in item for item in report["blockers"]))

    def test_invalid_host_disk_scope_is_not_counted(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["engines"]["mysql"]["host_disk_observation"]["scope"] = "unknown"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)
        self.assertEqual(report["decision"], "blocked")

    def test_different_measurement_methods_block_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[2]["method"]["timing_boundary"] = "server execution only"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "blocked")
        self.assertTrue(any("different schema, timing-boundary" in item for item in report["blockers"]))

    def test_repository_catalogue_remains_eligible_after_new_publications(self):
        path = Path(__file__).resolve().parents[1] / "data" / "recorded-results.json"
        catalogue = json.loads(path.read_text(encoding="utf-8"))
        report = assess_catalogue(catalogue, 3_000_000)
        self.assertEqual(report["decision"], "eligible_for_manual_trial_review")
        self.assertGreaterEqual(report["independent_storage_sessions"], 3)
        self.assertEqual(report["comparable_runner_profile_count"], 1)
        self.assertEqual(report["runner_profile"]["runner_image_version"], "20261214.36.1")
        self.assertEqual(report["blockers"], [])

    def test_invalid_storage_source_is_not_counted(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["engines"]["postgresql"]["database_storage_observation"]["source"] = "unverified"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)

    def test_writable_layer_growth_arithmetic_is_validated(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["engines"]["mysql"]["database_storage_observation"]["container_writable_layer_growth_bytes"] = 1
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)

    def test_engine_data_directory_must_match(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["engines"]["postgresql"]["database_storage_observation"]["data_directory"] = "/tmp/data"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)

    def test_engine_batches_must_report_same_host_filesystem_total(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["engines"]["mysql"]["host_disk_observation"]["total_bytes_at_start"] += 1_000_000
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)

    def test_rejects_invalid_scale_and_reserve(self):
        with self.assertRaises(ValueError):
            assess_catalogue({"runs": []}, 2_000_000)
        with self.assertRaises(ValueError):
            assess_catalogue({"runs": []}, 3_000_000, safety_reserve_bytes=0)
        with self.assertRaises(ValueError):
            assess_catalogue({"runs": []}, 3_000_000, minimum_sessions=True)
        with self.assertRaisesRegex(ValueError, "at least 3"):
            assess_catalogue({"runs": []}, 3_000_000, minimum_sessions=2)
        with self.assertRaisesRegex(ValueError, "at least 3"):
            assess_catalogue({"runs": []}, 3_000_000, minimum_sessions=0)


class AdditionalRunnerProfileValidationTests(unittest.TestCase):
    def test_sessions_with_different_runner_profiles_block_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[2]["runner_profile"]["runner_image_version"] = "different-image"
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 3)
        self.assertEqual(report["decision"], "blocked")
        self.assertTrue(any("different runner image" in item for item in report["blockers"]))

    def test_session_without_runner_profile_is_not_counted(self):
        run = make_run("16")
        run.pop("runner_profile")
        report = assess_catalogue({"runs": [run, make_run("17"), make_run("18")]}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)
        self.assertEqual(report["decision"], "blocked")

    def test_equivalent_integer_and_float_cpu_limits_share_profile(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[1]["runner_profile"]["container_limits"]["cpu_limit_cores"] = 2.0
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "eligible_for_manual_trial_review")
        self.assertEqual(report["comparable_runner_profile_count"], 1)

    def test_one_mib_host_memory_reporting_delta_keeps_same_runner_profile(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[1]["runner_profile"]["host_memory_mib"] = 15982
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["decision"], "eligible_for_manual_trial_review")
        self.assertEqual(report["comparable_runner_profile_count"], 1)
        self.assertEqual(report["host_memory_mib_range"], [15982, 15983])
        self.assertEqual(report["host_memory_profile_tolerance_mib"], 1)

    def test_host_memory_difference_above_tolerance_blocks_review(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[1]["runner_profile"]["host_memory_mib"] = 15985
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 3)
        self.assertEqual(report["decision"], "blocked")
        self.assertTrue(any("more than the 1 MiB profile tolerance" in item for item in report["blockers"]))

    def test_runner_root_capacity_must_match_host_disk_observation(self):
        runs = [make_run("16"), make_run("17"), make_run("18")]
        runs[0]["runner_profile"]["root_filesystem_total_bytes"] -= 1
        report = assess_catalogue({"runs": runs}, 3_000_000)
        self.assertEqual(report["independent_storage_sessions"], 2)
        self.assertEqual(report["decision"], "blocked")


if __name__ == "__main__":
    unittest.main()
