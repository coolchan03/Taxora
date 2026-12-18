import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_apportionment import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiApportionmentError,
    compute_83_125,
)
from taxora.reference_files import reference_path

ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83125258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"
FACTORS = dict(property_begin_ms="100", property_end_ms="200", annual_rent_ms="100",
               property_begin_everywhere="900", property_end_everywhere="1100",
               annual_rent_everywhere="50", payroll_ms="250", payroll_everywhere="500",
               sales_ms="300", sales_everywhere="1000")


class Mississippi83125Tests(unittest.TestCase):
    def test_part_i_property_payroll_and_sales_factors_rounded_to_four_places(self):
        result = compute_83_125(**FACTORS, method="financial_pipeline_wholesale_manufacturer")
        lines = result["lines"]
        self.assertEqual(lines["1d_ms"], Decimal("150"))
        self.assertEqual(lines["1e_ms"], Decimal("800"))
        self.assertEqual(lines["1f_ms"], Decimal("950"))
        self.assertEqual(lines["1g"], Decimal("67.8571"))
        self.assertEqual(lines["2"], Decimal("50.0000"))
        self.assertEqual(lines["3"], Decimal("30.0000"))
        self.assertEqual(lines["6e"], Decimal("49.2857"))
        self.assertEqual(result["line19_ratio_fraction"], Decimal("0.492857"))

    def test_retail_wholesale_uses_sales_factor(self):
        result = compute_83_125(**FACTORS, method="retail_wholesale")
        self.assertEqual(result["line19_ratio_percent"], Decimal("30.0000"))
        self.assertEqual(result["line19_ratio_fraction"], Decimal("0.300000"))

    def test_manufacturer_retail_weighted_average(self):
        result = compute_83_125(**FACTORS, method="retail_manufacturer")
        self.assertEqual(result["lines"]["5d"], Decimal("58.9286"))
        self.assertEqual(result["lines"]["5g"], Decimal("44.4643"))
        self.assertEqual(result["line19_ratio_percent"], Decimal("44.4643"))

    def test_major_pharma_special_formula_requires_and_uses_eligibility(self):
        with self.assertRaisesRegex(MississippiApportionmentError, "eligibility"):
            compute_83_125(**FACTORS, method="major_pharmaceutical_supplier")
        result = compute_83_125(**FACTORS, method="major_pharmaceutical_supplier",
                                pharma_supplier_eligible=True)
        self.assertEqual(result["line19_ratio_percent"], Decimal("53.1428"))

    def test_other_special_formula_requires_review_and_bounds(self):
        with self.assertRaisesRegex(MississippiApportionmentError, "reviewed supporting"):
            compute_83_125(**FACTORS, method="other_special_formula", special_formula_ratio="0.5")
        result = compute_83_125(**FACTORS, method="other_special_formula",
                                special_formula_ratio="0.43219876", special_formula_reviewed=True)
        self.assertEqual(result["line19_ratio_percent"], Decimal("43.2199"))
        with self.assertRaisesRegex(MississippiApportionmentError, "from 0 to 1"):
            compute_83_125(**FACTORS, method="other_special_formula",
                           special_formula_ratio="1.1", special_formula_reviewed=True)

    def test_zero_everywhere_denominator_and_invalid_factor_refused(self):
        with self.assertRaisesRegex(MississippiApportionmentError, "everywhere property factor"):
            compute_83_125(**dict(FACTORS, property_begin_everywhere="0",
                                  property_end_everywhere="0", annual_rent_everywhere="0"),
                           method="retail_wholesale")
        with self.assertRaisesRegex(MississippiApportionmentError, "cannot exceed"):
            compute_83_125(**dict(FACTORS, sales_ms="1001"), method="retail_wholesale")

    def test_sources_match_2025_reference_pdfs(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
