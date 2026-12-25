import json
import unittest
from unittest.mock import patch

from scripts.inspect_runner_filesystems import capture_command, collect, filesystem_record


class RunnerFilesystemDiagnosticTests(unittest.TestCase):
    @patch("scripts.inspect_runner_filesystems.subprocess.run")
    def test_capture_command_preserves_nonzero_exit(self, run):
        run.return_value = type("Result", (), {"returncode": 127, "stdout": "", "stderr": "missing"})()
        result = capture_command(["lsblk"])
        self.assertFalse(result["available"])
        self.assertEqual(result["returncode"], 127)
        self.assertEqual(result["argv"], ["lsblk"])

    @patch("scripts.inspect_runner_filesystems.subprocess.run", side_effect=FileNotFoundError("findmnt missing"))
    def test_capture_command_records_missing_utility_without_aborting(self, run):
        result = capture_command(["findmnt"])
        self.assertFalse(result["available"])
        self.assertIsNone(result["returncode"])
        self.assertIn("missing", result["error"])

    @patch("scripts.inspect_runner_filesystems.shutil.disk_usage")
    @patch("scripts.inspect_runner_filesystems.subprocess.run")
    def test_filesystem_record_keeps_mount_and_df_separate(self, run, disk_usage):
        disk_usage.return_value = type("Usage", (), {"total": 1000, "used": 400, "free": 600})()
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": json.dumps({"filesystems": [
                {"source": "/dev/root", "fstype": "ext4", "target": "/", "options": "rw"}
            ]})})(),
            type("Result", (), {"returncode": 0, "stdout": "Filesystem Type 1B-blocks Used Available"})(),
        ]
        result = filesystem_record("/")
        self.assertEqual(result["capacity_bytes"], 1000)
        self.assertEqual(result["mount"]["source"], "/dev/root")
        self.assertEqual(result["mount"]["filesystem_type"], "ext4")
        self.assertTrue(result["df"]["available"])

    @patch("scripts.inspect_runner_filesystems.shutil.disk_usage")
    @patch("scripts.inspect_runner_filesystems.subprocess.run")
    def test_collect_marks_output_as_diagnostic_not_measurement(self, run, disk_usage):
        disk_usage.return_value = type("Usage", (), {"total": 1000, "used": 400, "free": 600})()
        run.side_effect = [
            type("Result", (), {"returncode": 0, "stdout": json.dumps({"filesystems": [
                {"source": "/dev/root", "fstype": "ext4", "target": "/", "options": "rw"}
            ]})})(),
            type("Result", (), {"returncode": 0, "stdout": "df output"})(),
            type("Result", (), {"returncode": 0, "stdout": json.dumps({"filesystems": [
                {"source": "/dev/root", "fstype": "ext4", "target": "/", "options": "rw"}
            ]})})(),
            type("Result", (), {"returncode": 0, "stdout": "df output"})(),
            type("Result", (), {"returncode": 0, "stdout": '{"blockdevices": []}'})(),
        ]
        result = collect("/workspace")
        self.assertEqual(result["record_type"], "runner_filesystem_diagnostics")
        self.assertEqual(result["result_type"], "infrastructure_diagnostic_not_performance_measurement")
        self.assertEqual(result["filesystems"]["workspace"]["path"], "/workspace")
        self.assertIn("not a performance metric", result["interpretation"])


if __name__ == "__main__":
    unittest.main()
