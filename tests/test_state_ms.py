import unittest
from taxora.state_ms import (
    MSRefused, individual_status, corporate_status,
    individual_income_tax, corporate_income_franchise_tax,
    PINNED_PACKAGES,
)

# All rate and line values below are SYNTHETIC test fixtures, not Mississippi law.
SYNTHETIC_INDIVIDUAL_PIN = {
    "tax_year": 2025,
    "source": "synthetic-test-fixture",
    "exempt_first": 10000,
    "rate": "0.0500",
    "form": "80-105",
    "line_text": {"line_1": "synthetic line 1 text"},
}


class MSStatusTests(unittest.TestCase):
    def test_no_package_pinned_by_default(self):
        self.assertEqual(PINNED_PACKAGES, {})

    def test_individual_status_marks_2025_review_only_calculation_partial(self):
        st = individual_status(2025)
        self.assertEqual(st["status"], "partially_supported")
        self.assertTrue(st["computable"])
        self.assertEqual(len(st["sources"]), 2)
        self.assertTrue(any("nonresident" in d for d in st["diagnostics"]))

    def test_corporate_status_refuses_without_pin(self):
        st = corporate_status(2025)
        self.assertEqual(st["status"], "unverified")
        self.assertFalse(st["computable"])
        self.assertTrue(any("83-" in d for d in st["diagnostics"]))

    def test_individual_tax_refused_without_pin(self):
        with self.assertRaises(MSRefused):
            individual_income_tax(2025, 50000)

    def test_corporate_tax_refused_without_pin(self):
        with self.assertRaises(MSRefused):
            corporate_income_franchise_tax(2025, 50000)

    def test_other_year_refused_even_if_other_year_pinned(self):
        pins = {2025: SYNTHETIC_INDIVIDUAL_PIN}
        with self.assertRaises(MSRefused):
            individual_income_tax(2024, 50000, pins=pins)

    def test_non_2025_year_is_refused(self):
        with self.assertRaises(MSRefused):
            individual_income_tax(2023, 50000)


class MSIndividualCalcTests(unittest.TestCase):
    def test_pinned_synthetic_calc_applies_exempt_and_rate(self):
        pins = {2025: SYNTHETIC_INDIVIDUAL_PIN}
        out = individual_income_tax(2025, 30000, pins=pins)
        self.assertEqual(out["tax"], 1000)  # (30000-10000) * 0.05
        self.assertEqual(out["form"], "80-105")

    def test_pinned_synthetic_calc_zero_below_exempt(self):
        pins = {2025: SYNTHETIC_INDIVIDUAL_PIN}
        self.assertEqual(individual_income_tax(2025, 8000, pins=pins)["tax"], 0)

    def test_negative_income_refused(self):
        pins = {2025: SYNTHETIC_INDIVIDUAL_PIN}
        with self.assertRaises(MSRefused):
            individual_income_tax(2025, -1, pins=pins)


if __name__ == "__main__":
    unittest.main()
