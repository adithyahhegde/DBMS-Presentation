import unittest

from scripts.guard_scale_trial import (
    DEFAULT_RESERVE_BYTES,
    assess_live_capacity,
    validate_preflight,
)


def eligible_preflight():
    growth = {"postgresql": 412_000_000, "mysql": 176_000_000}
    projected = sum(value * 2 for value in growth.values())
    return {
        "record_type": "scale_feasibility_preflight",
        "target_scale_rows": 3_000_000,
        "base_scale_rows": 1_000_000,
        "decision": "eligible_for_manual_trial_review",
        "blockers": [],
        "required_independent_storage_sessions": 3,
        "independent_storage_sessions": 3,
        "workflow_run_ids": ["101", "102", "103"],
        "source_revisions": ["a" * 40, "b" * 40, "c" * 40],
        "engine_versions": {"postgresql": ["17.12"], "mysql": ["8.4.13"]},
        "method_signatures": [["customer/sales_order/write_probe", "client fetch and commit", 3, 1]],
        "worst_observed_1m_volume_growth_bytes": growth,
        "screening_projection": {
            "projected_additional_combined_volume_bytes": projected,
            "safety_reserve_bytes": DEFAULT_RESERVE_BYTES,
        },
    }


class GuardPreflightContractTests(unittest.TestCase):
    def test_valid_preflight_passes_and_records_evidence_ids(self):
        report = assess_live_capacity(eligible_preflight(), 10_000_000_000, ["postgresql", "mysql"])
        self.assertEqual(report["decision"], "pass")
        self.assertEqual(report["preflight_workflow_run_ids"], ["101", "102", "103"])
        self.assertEqual(report["projected_additional_database_volume_bytes"], 1_176_000_000)

    def test_each_engine_guard_projects_only_remaining_engine(self):
        report = assess_live_capacity(eligible_preflight(), 5_000_000_000, ["mysql"])
        self.assertEqual(report["projected_additional_database_volume_bytes"], 352_000_000)
        self.assertEqual(report["required_free_bytes"], 4_552_000_000)

    def test_duplicate_workflow_ids_are_rejected(self):
        preflight = eligible_preflight()
        preflight["workflow_run_ids"] = ["101", "101", "103"]
        with self.assertRaisesRegex(ValueError, "uniquely identify"):
            validate_preflight(preflight)

    def test_missing_source_revision_is_rejected(self):
        preflight = eligible_preflight()
        preflight["source_revisions"][1] = "short"
        with self.assertRaisesRegex(ValueError, "source revisions"):
            validate_preflight(preflight)

    def test_engine_version_mismatch_is_rejected(self):
        preflight = eligible_preflight()
        preflight["engine_versions"]["mysql"] = ["8.4.13", "8.4.14"]
        with self.assertRaisesRegex(ValueError, "one exact mysql version"):
            validate_preflight(preflight)

    def test_mixed_method_signatures_are_rejected(self):
        preflight = eligible_preflight()
        preflight["method_signatures"].append(["other-schema", "server-only", 3, 1])
        with self.assertRaisesRegex(ValueError, "one benchmark method"):
            validate_preflight(preflight)

    def test_projection_must_match_per_engine_growth(self):
        preflight = eligible_preflight()
        preflight["screening_projection"]["projected_additional_combined_volume_bytes"] += 1
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_preflight(preflight)

    def test_preflight_reserve_must_match_fixed_policy(self):
        preflight = eligible_preflight()
        preflight["screening_projection"]["safety_reserve_bytes"] -= 1
        with self.assertRaisesRegex(ValueError, "fixed guard policy"):
            validate_preflight(preflight)

    def test_caller_cannot_lower_operational_reserve(self):
        with self.assertRaisesRegex(ValueError, "cannot be overridden"):
            assess_live_capacity(eligible_preflight(), 10_000_000_000, ["mysql"], 1)

    def test_stale_or_blocked_decision_is_rejected(self):
        preflight = eligible_preflight()
        preflight["decision"] = "blocked"
        with self.assertRaisesRegex(ValueError, "blocked or contains blockers"):
            validate_preflight(preflight)

    def test_live_free_space_must_be_nonnegative_integer(self):
        with self.assertRaisesRegex(ValueError, "Live free-space"):
            assess_live_capacity(eligible_preflight(), True, ["mysql"])

    def test_duplicate_or_unknown_remaining_engines_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "unique subset"):
            assess_live_capacity(eligible_preflight(), 10_000_000_000, ["mysql", "mysql"])
        with self.assertRaisesRegex(ValueError, "unique subset"):
            assess_live_capacity(eligible_preflight(), 10_000_000_000, ["oracle"])


if __name__ == "__main__":
    unittest.main()
