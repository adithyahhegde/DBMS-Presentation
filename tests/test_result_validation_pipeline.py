import json
import unittest

from scripts.summarize_ci_benchmark import validate_result_validation


class ResultValidationPipelineTests(unittest.TestCase):
    def row(self, evidence, repetition=1):
        payload = dict(evidence)
        payload.setdefault("repetition", repetition)
        return {"result_validation": json.dumps(payload)}

    def validate(self, row, engine, workload, repetition=1):
        return validate_result_validation(
            row, engine, workload, repetition, expected_rows=1_000_000, write_rows=10_000, expected_sum_cents=12345
        )

    def test_select_and_join_require_exact_fetched_row_count(self):
        for workload in ("select", "join"):
            good = {"passed": True, "rows_fetched": 1_000_000, "expected_rows_match": True}
            self.assertTrue(self.validate(self.row(good), "postgresql", workload)["passed"])
            with self.assertRaisesRegex(ValueError, "result shape"):
                self.validate(self.row(dict(good, rows_fetched=999_999)), "postgresql", workload)

    def test_count_requires_exact_count_result(self):
        good = {"passed": True, "count_result": 1_000_000, "expected_rows_match": True}
        self.assertTrue(self.validate(self.row(good), "mysql", "count")["passed"])
        with self.assertRaisesRegex(ValueError, "result shape"):
            self.validate(self.row(dict(good, count_result=999_999)), "mysql", "count")

    def test_sum_requires_non_null_result(self):
        good = {"passed": True, "sum_non_null": True, "sum_cents": 12345, "expected_sum_match": True}
        self.assertTrue(self.validate(self.row(good), "postgresql", "sum")["passed"])
        with self.assertRaisesRegex(ValueError, "result shape"):
            self.validate(self.row(dict(good, sum_non_null=False)), "postgresql", "sum")

    def test_rejects_sum_mismatch_against_preparation_oracle(self):
        good = {"passed": True, "sum_non_null": True, "sum_cents": 12344}
        with self.assertRaisesRegex(ValueError, "result shape"):
            self.validate(self.row(good), "postgresql", "sum")

    def test_writes_require_expected_marked_rows(self):
        for workload in ("insert", "update"):
            good = {"passed": True, "verified_write_rows": 10_000}
            self.assertTrue(self.validate(self.row(good), "mysql", workload)["passed"])
            with self.assertRaisesRegex(ValueError, "result shape"):
                self.validate(self.row(dict(good, verified_write_rows=9_999)), "mysql", workload)

    def test_rejects_failed_missing_and_malformed_evidence(self):
        for row in ({}, {"result_validation": "not-json"}, self.row({"passed": False})):
            with self.assertRaises(ValueError):
                self.validate(row, "postgresql", "sum")

    def test_rejects_evidence_from_a_different_repetition(self):
        evidence = {"passed": True, "sum_non_null": True, "repetition": 2}
        with self.assertRaisesRegex(ValueError, "repetition"):
            self.validate(self.row(evidence, repetition=1), "postgresql", "sum", repetition=1)


if __name__ == "__main__":
    unittest.main()
