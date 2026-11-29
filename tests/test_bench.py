import unittest

from lab.bench import aggregate, run_trial, validate_expression


BASELINE = "mean(values)"
MEDIAN = "median(values)"
CASES = [
    {"values": [3, 4, 5], "expected": 4, "tolerance": 0},
    {"values": [1, 1, 100], "expected": 1, "tolerance": 0},
]


class BenchTests(unittest.TestCase):
    def test_robust_estimator_improves_fixed_panels(self):
        trial = run_trial(BASELINE, MEDIAN, CASES)
        self.assertTrue(trial["passed"], trial["reason"])
        self.assertTrue(trial["agent_cases_passed"])
        self.assertLess(trial["candidate_mae"], trial["baseline_mae"])
        self.assertEqual(len(trial["panels"]), 20)
        self.assertEqual(run_trial(BASELINE, MEDIAN, CASES), trial)
        self.assertEqual(trial["max_regression"], 1.0)

    def test_identical_estimator_is_retained(self):
        trial = run_trial(MEDIAN, MEDIAN, CASES)
        self.assertFalse(trial["passed"])
        self.assertEqual(trial["gain"], 0)
        self.assertTrue(trial["agent_cases_passed"])

    def test_a_regression_vetoes_average_improvement(self):
        candidate = "median(values) + 1"
        cases = [{"values": [1], "expected": 2, "tolerance": 0}]
        trial = run_trial(BASELINE, candidate, cases)
        self.assertGreater(trial["gain"], 0)
        self.assertGreater(trial["max_regression"], trial["max_regression_allowed"])
        self.assertFalse(trial["passed"])

    def test_failed_agent_case_blocks_promotion(self):
        failing = [{"values": [1, 2], "expected": 0, "tolerance": 0.2}]
        trial = run_trial(BASELINE, MEDIAN, failing)
        self.assertFalse(trial["agent_cases_passed"])
        self.assertFalse(trial["passed"])
        self.assertEqual(trial["agent_cases"][0]["actual"], 1.5)

    def test_evidence_must_be_nonempty_bounded_and_finite(self):
        broken = [[], CASES * 33, None, [None], [{"expected": 3}],
                  [dict(CASES[0], values=[])], [dict(CASES[0], values=[1] * 129)],
                  [dict(CASES[0], values=[10**100])], [dict(CASES[0], values=[True])],
                  [dict(CASES[0], expected=float("nan"))],
                  [dict(CASES[0], tolerance=float("inf"))], [dict(CASES[0], tolerance=-1)]]
        for cases in broken:
            with self.subTest(cases=cases):
                result = run_trial(BASELINE, MEDIAN, cases)
                self.assertFalse(result["passed"])
                self.assertFalse(result["agent_cases_passed"])
                self.assertTrue(result["reason"])

    def test_combination_and_trimmed_estimator(self):
        self.assertEqual(aggregate("0.5*(min(values)+max(values))", [2, 8, 10]), 6)
        self.assertEqual(aggregate("trimmed_mean(values)", [90, 5, 6, 7]), 6.5)
        self.assertEqual(aggregate("trimmed_mean(values)", [0, 10]), 5)
        self.assertEqual(aggregate("-(-median(values)) / 2", [10]), 5)

    def test_ast_rejects_python_constructs_and_excessive_complexity(self):
        invalid = ["values", "values[0]", "values.count(0)", "len(values)",
                   "min(*values)", "mean(values=values)", "max(1, 2)", "True",
                   "'mean(values)'", "1e400", "1 ** 2", "lambda: 1", "1 # note",
                   "1+" * 35 + "1", "-" * 20 + "2", "1" * 241, "", None]
        for expression in invalid:
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    validate_expression(expression)
                self.assertFalse(run_trial(BASELINE, expression, CASES)["passed"])

    def test_invalid_arithmetic_cannot_promote(self):
        for expression in ["1 / 0", "1 / 1e-320", "1000000 * 1000000"]:
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    aggregate(expression, [1])
                self.assertFalse(run_trial(BASELINE, expression, CASES)["passed"])

    def test_case_specific_arithmetic_failure_blocks_promotion(self):
        expression = "median(values) + 0/max(values)"
        cases = CASES + [{"values": [0], "expected": 0, "tolerance": 0}]
        result = run_trial(BASELINE, expression, cases)
        self.assertIsNotNone(result["candidate_mae"])
        self.assertFalse(result["passed"])
        self.assertFalse(result["agent_cases_passed"])


if __name__ == "__main__":
    unittest.main()
