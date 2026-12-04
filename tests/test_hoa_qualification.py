"""Section 528 qualification tests, with expected values from the 2025 Form 1120-H
instructions (Items B and C). Synthetic amounts only."""
import unittest
from decimal import Decimal

from taxora.hoa_qualification import evaluate


def run(gross="1000.00", exempt="1000.00", expenditures="1000.00", qualifying="1000.00"):
    return evaluate(gross_income=gross, exempt_function_income=exempt,
                    expenditures=expenditures, qualifying_expenditures=qualifying)


class GrossIncomeTestTests(unittest.TestCase):
    def test_exactly_sixty_percent_passes(self):
        result = run(exempt="600.00")
        self.assertTrue(result.gross_income_test_met)
        self.assertEqual(result.gross_income_ratio, Decimal("0.6000"))

    def test_just_below_sixty_percent_fails(self):
        result = run(exempt="599.99")
        self.assertFalse(result.gross_income_test_met)

    def test_zero_gross_income_cannot_show_the_test(self):
        result = run(gross="0.00", exempt="0.00")
        self.assertFalse(result.gross_income_test_met)
        self.assertIsNone(result.gross_income_ratio)

    def test_exempt_income_above_gross_is_rejected(self):
        with self.assertRaises(ValueError):
            run(gross="100.00", exempt="100.01")


class ExpenditureTestTests(unittest.TestCase):
    def test_exactly_ninety_percent_passes(self):
        result = run(expenditures="1000.00", qualifying="900.00")
        self.assertTrue(result.expenditure_test_met)
        self.assertEqual(result.expenditure_ratio, Decimal("0.9000"))

    def test_just_below_ninety_percent_fails(self):
        result = run(expenditures="1000.00", qualifying="899.99")
        self.assertFalse(result.expenditure_test_met)

    def test_no_expenditures_cannot_show_the_test(self):
        result = run(expenditures="0.00", qualifying="0.00")
        self.assertFalse(result.expenditure_test_met)
        self.assertIsNone(result.expenditure_ratio)

    def test_qualifying_above_total_is_rejected(self):
        with self.assertRaises(ValueError):
            run(expenditures="100.00", qualifying="100.01")


class QualifiesTests(unittest.TestCase):
    def test_both_tests_required(self):
        self.assertTrue(run(exempt="600.00", expenditures="1000.00", qualifying="900.00").qualifies)
        self.assertFalse(run(exempt="599.99", expenditures="1000.00", qualifying="900.00").qualifies)
        self.assertFalse(run(exempt="600.00", expenditures="1000.00", qualifying="899.99").qualifies)


class InputValidationTests(unittest.TestCase):
    def test_missing_amount_is_not_zero(self):
        with self.assertRaises(ValueError):
            run(exempt=None)

    def test_negative_amount_is_rejected(self):
        with self.assertRaises(ValueError):
            run(gross="-1.00", exempt="0.00")

    def test_malformed_amount_is_rejected(self):
        for bad in ("1,000.00", "1e3", 1.5, "NaN"):
            with self.subTest(value=bad), self.assertRaises(ValueError):
                run(gross=bad)

    def test_integer_amounts_are_accepted(self):
        result = run(gross=1000, exempt=600, expenditures=1000, qualifying=900)
        self.assertTrue(result.qualifies)


if __name__ == "__main__":
    unittest.main()
