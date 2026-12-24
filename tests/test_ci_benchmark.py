import unittest
from unittest.mock import patch
from scripts.run_ci_benchmark import disk_capacity_snapshot, parse_bytes, parse_memory_usage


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

    def test_rejects_unknown_format_or_unit(self):
        with self.assertRaises(ValueError):
            parse_memory_usage("not available")
        with self.assertRaises(ValueError):
            parse_bytes("10widgets")


if __name__ == "__main__":
    unittest.main()
