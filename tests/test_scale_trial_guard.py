import unittest

from scripts.guard_scale_trial import DEFAULT_RESERVE_BYTES, assess_live_capacity


def preflight():
    growth = {"postgresql": 412_923_044, "mysql": 176_581_834}
    return {
        "record_type": "scale_feasibility_preflight",
        "base_scale_rows": 1_000_000,
        "target_scale_rows": 3_000_000,
        "decision": "eligible_for_manual_trial_review",
        "blockers": [],
        "required_independent_storage_sessions": 3,
        "independent_storage_sessions": 3,
        "workflow_run_ids": ["run-101", "run-102", "run-103"],
        "source_revisions": ["a" * 40, "b" * 40, "c" * 40],
        "engine_versions": {"postgresql": ["17.12"], "mysql": ["8.4.13"]},
        "method_signatures": [["customer/sales_order/write_probe", "client fetch and commit", 3, 1]],
        "worst_observed_1m_volume_growth_bytes": growth,
        "screening_projection": {
            "projected_additional_combined_volume_bytes": sum(value * 2 for value in growth.values()),
            "safety_reserve_bytes": DEFAULT_RESERVE_BYTES,
        },
    }


class ScaleTrialGuardTests(unittest.TestCase):
    def test_combined_projection_and_reserve(self):
        result = assess_live_capacity(preflight(), 9_000_000_000, ["postgresql", "mysql"])
        self.assertEqual(result["decision"], "pass")
        self.assertEqual(result["projected_additional_database_volume_bytes"], 1_179_009_756)
        self.assertEqual(result["required_free_bytes"], 5_379_009_756)

    def test_second_engine_only_projection(self):
        result = assess_live_capacity(preflight(), 4_800_000_000, ["mysql"])
        self.assertEqual(result["projected_additional_database_volume_bytes"], 353_163_668)
        self.assertEqual(result["required_free_bytes"], 4_553_163_668)

    def test_insufficient_space_blocks(self):
        self.assertEqual(
            assess_live_capacity(preflight(), 5_000_000_000, ["postgresql", "mysql"])["decision"],
            "blocked",
        )

    def test_blocked_preflight_rejected(self):
        item = preflight()
        item["decision"] = "blocked"
        with self.assertRaisesRegex(ValueError, "blocked or contains blockers"):
            assess_live_capacity(item, 9_000_000_000, ["mysql"])

    def test_wrong_scale_rejected(self):
        item = preflight()
        item["target_scale_rows"] = 5_000_000
        with self.assertRaisesRegex(ValueError, "1M-to-3M"):
            assess_live_capacity(item, 9_000_000_000, ["mysql"])

    def test_insufficient_sessions_rejected(self):
        item = preflight()
        item["independent_storage_sessions"] = 2
        with self.assertRaisesRegex(ValueError, "At least three"):
            assess_live_capacity(item, 9_000_000_000, ["mysql"])

    def test_boolean_growth_rejected(self):
        item = preflight()
        item["worst_observed_1m_volume_growth_bytes"]["mysql"] = True
        with self.assertRaisesRegex(ValueError, "mysql"):
            assess_live_capacity(item, 9_000_000_000, ["mysql"])

    def test_duplicate_engine_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique subset"):
            assess_live_capacity(preflight(), 9_000_000_000, ["mysql", "mysql"])

    def test_invalid_reserve_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot be overridden"):
            assess_live_capacity(preflight(), 9_000_000_000, ["mysql"], 0)

    def test_boolean_free_space_rejected(self):
        with self.assertRaisesRegex(ValueError, "free-space"):
            assess_live_capacity(preflight(), True, ["mysql"])


if __name__ == "__main__":
    unittest.main()
