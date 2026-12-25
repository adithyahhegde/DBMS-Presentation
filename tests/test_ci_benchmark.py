import unittest
from unittest.mock import patch
from scripts.run_ci_benchmark import disk_capacity_snapshot, docker_storage_snapshot, parse_bytes, parse_memory_usage, storage_observation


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

    def test_rejects_unknown_format_or_unit(self):
        with self.assertRaises(ValueError):
            parse_memory_usage("not available")
        with self.assertRaises(ValueError):
            parse_bytes("10widgets")


if __name__ == "__main__":
    unittest.main()
