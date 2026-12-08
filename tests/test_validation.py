"""Tests for the validation suite itself."""

import unittest

from battery_thermal_model.validation import format_validation_report, run_validations


class TestValidation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = run_validations()
        cls.by_name = {case.name: case for case in cls.cases}

    def test_all_cases_pass(self):
        failing = [case.name for case in self.cases if not case.passed]
        self.assertEqual(failing, [])

    def test_case_count(self):
        self.assertEqual(len(self.cases), 9)

    def test_bernardi_case_exact(self):
        case = self.by_name["bernardi_total_heat"]
        self.assertAlmostEqual(case.expected, 0.182962)
        self.assertLess(case.abs_error, 1e-9)

    def test_steady_state_error_small(self):
        case = self.by_name["one_node_steady_state"]
        self.assertLess(case.abs_error, 0.05)

    def test_report_format(self):
        report = format_validation_report(self.cases)
        self.assertIn("9/9 validation cases passed", report)


if __name__ == "__main__":
    unittest.main()
