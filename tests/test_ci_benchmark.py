import unittest
from decimal import Decimal
from unittest.mock import patch
from scripts.run_ci_benchmark import disk_capacity_snapshot, docker_storage_snapshot, parse_bytes, parse_memory_usage, storage_observation, memory_sampling_quality, append_memory_sample


class DockerMemoryParserTests(unittest.TestCase):
    def test_binary_and_decimal_units(self):
        self.assertEqual(parse_bytes("1.5MiB"), int(1.5 * 1024**2))
        self.assertEqual(parse_bytes("2GB"), 2_000_000_000)
        self.assertEqual(parse_bytes("8GiB"), 8 * 1024**3)
        self.assertEqual(parse_bytes("512B"), 512)

    def test_docker_memory_usage_and_limit(self):
        usage, limit = parse_memory_usage("123.4MiB / 8GiB")
        self.assertEqual(usage, int(123.4 * 1024**2))
        self.assertEqual(limit, 8 * 1024**3)

    def test_docker_stats_cursor_control_prefix_is_removed(self):
        # Docker's interactive stats renderer may emit CSI cursor-home before a value.
        usage, limit = parse_memory_usage("\x1b[H24.51MiB / 8GiB\r\n")
        self.assertEqual(usage, int(24.51 * 1024**2))
        self.assertEqual(limit, 8 * 1024**3)

    def test_docker_stats_sgr_and_cursor_sequences_are_removed(self):
        usage, limit = parse_memory_usage("\x1b[32m123.4MiB\x1b[0m / \x1b[H8GiB")
        self.assertEqual(usage, int(123.4 * 1024**2))
        self.assertEqual(limit, 8 * 1024**3)

    def test_docker_stats_nonprinting_controls_do_not_corrupt_values(self):
        self.assertEqual(parse_bytes("24.51MiB\x00\x07\r"), int(24.51 * 1024**2))

    def test_large_fractional_unit_conversion_avoids_float_rounding(self):
        value = "9007199.254740993GB"
        expected = int(Decimal("9007199.254740993") * 1000**3)
        self.assertGreater(expected, 2**53)
        self.assertEqual(parse_bytes(value), expected)

    @patch("scripts.run_ci_benchmark.shutil.disk_usage")
    def test_disk_capacity_snapshot_reports_host_filesystem_values(self, disk_usage):
        disk_usage.return_value = type("Usage", (), {"total": 1000, "used": 650, "free": 350})()
        self.assertEqual(disk_capacity_snapshot("/"), {
            "total_bytes": 1000, "used_bytes": 650, "free_bytes": 350
        })
        disk_usage.assert_called_once_with("/")

    @patch("scripts.run_ci_benchmark.subprocess.run")
    def test_docker_storage_snapshot_uses_exact_engine_mount(self, run):
        run.side_effect = [
            type("Result", (), {"stdout": '{"Mounts":[{"Type":"volume","Source":"/var/lib/docker/volumes/db-data/_data","Destination":"/var/lib/postgresql/data"}],"SizeRw":4096}'})(),
            type("Result", (), {"stdout": "123456 /var/lib/docker/volumes/db-data/_data\n"})(),
        ]
        result = docker_storage_snapshot("container123", "postgresql")
        self.assertEqual(result["volume_bytes"], 123456)
        self.assertEqual(result["container_writable_layer_bytes"], 4096)
        self.assertEqual(run.call_count, 2)
        self.assertEqual(result["data_directory"], "/var/lib/postgresql/data")
        self.assertEqual(run.call_args_list[1].args[0][:3], ["sudo", "du", "-sb"])

    @patch("scripts.run_ci_benchmark.subprocess.run")
    def test_docker_storage_snapshot_fails_closed_without_database_mount(self, run):
        run.return_value = type("Result", (), {"stdout": '{"Mounts":[],"SizeRw":0}'})()
        with self.assertRaisesRegex(RuntimeError, "not found"):
            docker_storage_snapshot("container123", "mysql")
        self.assertEqual(run.call_count, 1)

    def test_storage_observation_keeps_boundary_growth_and_scope_explicit(self):
        start = {"data_directory": "/var/lib/mysql", "mount_type": "volume", "volume_bytes": 100, "container_writable_layer_bytes": 20}
        end = {"data_directory": "/var/lib/mysql", "mount_type": "volume", "volume_bytes": 900, "container_writable_layer_bytes": 35}
        result = storage_observation(start, end, "mysql")
        self.assertEqual(result["volume_growth_bytes"], 800)
        self.assertEqual(result["container_writable_layer_growth_bytes"], 15)
        self.assertIn("two boundary snapshots", result["sampling_method"])
        self.assertNotIn("peak", result["metric"])

    def test_memory_sampling_quality_reports_actual_observed_gaps(self):
        samples = [
            {"elapsed_seconds": 0.0, "usage_bytes": 100, "limit_bytes": 1000},
            {"elapsed_seconds": 1.0, "usage_bytes": 200, "limit_bytes": 1000},
            {"elapsed_seconds": 3.4, "usage_bytes": 300, "limit_bytes": 1000},
        ]
        quality = memory_sampling_quality(samples, 1.0)
        self.assertEqual(quality["sample_count"], 3)
        self.assertEqual(quality["requested_interval_seconds"], 1.0)
        self.assertEqual(quality["observed_span_seconds"], 3.4)
        self.assertEqual(quality["minimum_observed_gap_seconds"], 1.0)
        self.assertEqual(quality["maximum_observed_gap_seconds"], 2.4)

    def test_memory_sampling_quality_rejects_non_monotonic_samples(self):
        samples = [
            {"elapsed_seconds": 1.0, "usage_bytes": 100, "limit_bytes": 1000},
            {"elapsed_seconds": 1.0, "usage_bytes": 200, "limit_bytes": 1000},
        ]
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            memory_sampling_quality(samples, 1.0)

    def test_memory_sampling_quality_requires_multiple_samples(self):
        with self.assertRaisesRegex(ValueError, "At least two"):
            memory_sampling_quality([{"elapsed_seconds": 0.0, "usage_bytes": 1, "limit_bytes": 100}], 1.0)

    def test_memory_sampling_quality_rejects_missing_or_invalid_byte_values(self):
        invalid = [
            {"elapsed_seconds": 0.0, "usage_bytes": -1, "limit_bytes": 100},
            {"elapsed_seconds": 0.0, "usage_bytes": True, "limit_bytes": 100},
            {"elapsed_seconds": 0.0, "usage_bytes": 1, "limit_bytes": 0},
            {"elapsed_seconds": 0.0, "usage_bytes": 1},
        ]
        for sample in invalid:
            with self.subTest(sample=sample), self.assertRaises(ValueError):
                memory_sampling_quality([sample, {"elapsed_seconds": 1.0, "usage_bytes": 2, "limit_bytes": 100}], 1.0)

    def test_memory_sampling_quality_rejects_container_limit_changes(self):
        samples = [
            {"elapsed_seconds": 0.0, "usage_bytes": 100, "limit_bytes": 1000},
            {"elapsed_seconds": 1.0, "usage_bytes": 200, "limit_bytes": 2000},
        ]
        with self.assertRaisesRegex(ValueError, "limit changed"):
            memory_sampling_quality(samples, 1.0)

    def test_streaming_stats_line_appends_timestamped_byte_observation(self):
        samples = []
        append_memory_sample(samples, 1.25, "123.4MiB / 8GiB\n")
        self.assertEqual(samples, [{
            "elapsed_seconds": 1.25,
            "usage_bytes": int(123.4 * 1024**2),
            "limit_bytes": 8 * 1024**3,
        }])

    def test_streaming_stats_ignores_standalone_erase_line_frame_update(self):
        samples = []
        self.assertFalse(append_memory_sample(samples, 1.0, "\\x1b[K\\r\\n"))
        self.assertEqual(samples, [])

    def test_streaming_stats_ignores_whitespace_after_control_sequence_removal(self):
        samples = []
        self.assertFalse(append_memory_sample(samples, 1.0, "\\x1b[0m  \\r\\n"))
        self.assertEqual(samples, [])

    def test_streaming_stats_does_not_count_control_only_lines_as_samples(self):
        samples = []
        self.assertFalse(append_memory_sample(samples, 1.0, "\\x1b[K"))
        self.assertTrue(append_memory_sample(samples, 2.0, "24.51MiB / 8GiB"))
        self.assertEqual(len(samples), 1)

    def test_streaming_stats_still_rejects_nonempty_unparseable_observation(self):
        with self.assertRaisesRegex(ValueError, "Expected Docker MEM USAGE / LIMIT"):
            append_memory_sample([], 1.0, "not-a-memory-value")

    def test_rejects_unknown_format_or_unit(self):
        with self.assertRaises(ValueError):
            parse_memory_usage("not available")
        with self.assertRaises(ValueError):
            parse_bytes("10widgets")


if __name__ == "__main__":
    unittest.main()
