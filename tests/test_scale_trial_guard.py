import unittest

from scripts.guard_scale_trial import evaluate_guard, REQUIRED_RESERVE_BYTES


def eligible_preflight():
    return {
        "record_type": "scale_feasibility_preflight",
        "target_scale_rows": 3_000_000,
        "base_scale_rows": 1_000_000,
        "worst_observed_1m_volume_growth_bytes": {"mysql": 176_581_834, "postgresql": 412_923_044},
        "decision": "eligible_for_manual_trial_review",
        "independent_storage_sessions": 3,
        "required_independent_storage_sessions": 3,
        "blockers": [],
        "screening_projection": {
            "projected_additional_combined_volume_bytes": 1_179_009_756
        },
    }


class ScaleTrialGuardTests(unittest.TestCase):
    def test_passes_when_live_free_space_covers_projection_and_reserve(self):
        report = evaluate_guard(eligible_preflight(), 3_000_000, 6_000_000_000)
        self.assertEqual(report["decision"], "guard_passed_manual_confirmation_already_required")
        self.assertEqual(report["required_live_free_bytes"], 5_379_009_756)
        self.assertEqual(report["remaining_engines"], ["mysql", "postgresql"])


    def test_remaining_engine_recheck_uses_only_that_engines_projection(self):
        report = evaluate_guard(
            eligible_preflight(), 3_000_000, 5_000_000_000,
            remaining_engines=("mysql",),
        )
        self.assertEqual(report["projected_additional_volume_bytes_for_remaining_engines"], 353_163_668)
        self.assertEqual(report["required_live_free_bytes"], 4_553_163_668)
        self.assertEqual(report["remaining_engines"], ["mysql"])

    def test_blocks_when_live_free_space_is_below_required(self):
        report = evaluate_guard(eligible_preflight(), 3_000_000, 5_379_009_755)
        self.assertEqual(report["decision"], "blocked_insufficient_live_free_space")

    def test_rejects_blocked_preflight(self):
        preflight = eligible_preflight()
        preflight["decision"] = "blocked"
        with self.assertRaisesRegex(ValueError, "not eligible"):
            evaluate_guard(preflight, 3_000_000, 10_000_000_000)

    def test_rejects_wrong_target_scale(self):
        with self.assertRaisesRegex(ValueError, "Only the manually reviewed 3M"):
            evaluate_guard(eligible_preflight(), 5_000_000, 10_000_000_000)

    def test_rejects_mismatched_preflight_target(self):
        preflight = eligible_preflight()
        preflight["target_scale_rows"] = 5_000_000
        with self.assertRaisesRegex(ValueError, "does not match"):
            evaluate_guard(preflight, 3_000_000, 10_000_000_000)

    def test_requires_three_independent_storage_sessions(self):
        preflight = eligible_preflight()
        preflight["independent_storage_sessions"] = 2
        with self.assertRaisesRegex(ValueError, "required independent storage"):
            evaluate_guard(preflight, 3_000_000, 10_000_000_000)

    def test_rejects_invalid_projection(self):
        preflight = eligible_preflight()
        preflight["screening_projection"]["projected_additional_combined_volume_bytes"] = float("nan")
        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            evaluate_guard(preflight, 3_000_000, 10_000_000_000)

    def test_reserve_is_not_optional_or_zero(self):
        with self.assertRaisesRegex(ValueError, "reserve_bytes"):
            evaluate_guard(eligible_preflight(), 3_000_000, 10_000_000_000, reserve_bytes=0)

    def test_boolean_is_not_accepted_as_a_byte_count(self):
        with self.assertRaisesRegex(ValueError, "live_free_bytes"):
            evaluate_guard(eligible_preflight(), 3_000_000, True)


if __name__ == "__main__":
    unittest.main()
