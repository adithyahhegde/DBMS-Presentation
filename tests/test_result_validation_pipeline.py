import json
import unittest
from scripts.summarize_ci_benchmark import validate_result_validation

class ResultValidationPipelineTests(unittest.TestCase):
    def row(self, evidence):
        return {"result_validation": json.dumps(evidence)}

    def test_select_and_join_require_exact_fetched_row_count(self):
        for workload in ("select", "join"):
            good = {"passed": True, "rows_fetched": 1000000, "expected_rows_match": True}
            self.assertTrue(validate_result_validation(self.row(good), "postgresql", workload, 1000000, 10000)["passed"])
            with self.assertRaisesRegex(ValueError, "result shape"):
                validate_result_validation(self.row(dict(good, rows_fetched=999999)), "postgresql", workload, 1000000, 10000)

    def test_count_requires_exact_count_result(self):
        good = {"passed": True, "count_result": 1000000, "expected_rows_match": True}
        self.assertTrue(validate_result_validation(self.row(good), "mysql", "count", 1000000, 10000)["passed"])
        with self.assertRaisesRegex(ValueError, "result shape"):
            validate_result_validation(self.row(dict(good, count_result=999999)), "mysql", "count", 1000000, 10000)

    def test_sum_requires_non_null_result(self):
        with self.assertRaisesRegex(ValueError, "result shape"):
            validate_result_validation(self.row({"passed": True, "sum_non_null": False}), "postgresql", "sum", 1000000, 10000)

    def test_writes_require_expected_marked_rows(self):
        for workload in ("insert", "update"):
            self.assertTrue(validate_result_validation(self.row({"passed": True, "verified_write_rows": 10000}), "mysql", workload, 1000000, 10000)["passed"])
            with self.assertRaisesRegex(ValueError, "result shape"):
                validate_result_validation(self.row({"passed": True, "verified_write_rows": 9999}), "mysql", workload, 1000000, 10000)

    def test_rejects_failed_missing_and_malformed_evidence(self):
        for row in ({}, {"result_validation": "not-json"}, self.row({"passed": False})):
            with self.assertRaises(ValueError):
                validate_result_validation(row, "postgresql", "sum", 1000000, 10000)

if __name__ == "__main__":
    unittest.main()
