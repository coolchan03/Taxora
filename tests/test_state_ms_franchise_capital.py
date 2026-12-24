import hashlib
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.state_ms_franchise_capital import (
    FORM_SHA256, INSTRUCTIONS_SHA256, MississippiFranchiseCapitalError,
    compute_83_110,
)
from taxora.reference_files import reference_path

ROOT = reference_path("state-local", "US-MS", "2025")
FORM = "83110258.pdf"
INSTRUCTIONS = "2025%20CIT%20INSTRUCTIONS%2083-100%20-%20Final%20%2001.14.2026.pdf"
BASE = dict(capital_stock="100000", paid_in_capital="100000", surplus_retained_earnings="100000",
            shareholder_affiliate_loans="0", other_capital_elements="0", treasury_stock="0",
            holding_company_exclusion="0", is_100_percent_mississippi=True,
            assessed_property_by_county=[{"county_code": "25", "real_property": "250000",
                                          "personal_property": "100000"}],
            capital_exemption="50000", is_initial_return=False, tax_period_months=12)


class Mississippi83110Tests(unittest.TestCase):
    def test_100_percent_mississippi_capital_and_assessed_floor(self):
        result = compute_83_110(**BASE)
        lines = result["lines"]
        self.assertEqual(lines["8"], Decimal("300000"))
        self.assertEqual(lines["13"], Decimal("300000"))
        self.assertEqual(lines["14"], Decimal("350000"))
        self.assertEqual(lines["15"], Decimal("350000"))
        self.assertEqual(lines["18"], Decimal("300000"))

    def test_multistate_property_receipts_ratio_and_short_year_proration(self):
        result = compute_83_110(
            **dict(BASE, is_100_percent_mississippi=False, capital_exemption="0",
                   assessed_property_by_county=[{"county_code": "25", "real_property": "300000",
                                                 "personal_property": "0"}],
                   mississippi_property="200000", everywhere_property="400000",
                   mississippi_gross_receipts="300000", everywhere_gross_receipts="600000",
                   tax_period_months=6))
        lines = result["lines"]
        self.assertEqual(lines["11A"], Decimal("500000"))
        self.assertEqual(lines["11B"], Decimal("1000000"))
        self.assertEqual(lines["12"], Decimal("0.5"))
        self.assertEqual(lines["13"], Decimal("150000"))
        self.assertEqual(lines["15"], Decimal("300000"))
        self.assertEqual(lines["16"], Decimal("150000"))
        self.assertEqual(lines["18"], Decimal("150000"))

    def test_initial_short_year_is_not_prorated(self):
        result = compute_83_110(**dict(BASE, is_initial_return=True, tax_period_months=3))
        self.assertEqual(result["lines"]["16"], Decimal("350000"))

    def test_final_taxable_capital_rounds_up_to_next_thousand(self):
        result = compute_83_110(**dict(BASE, capital_stock="100001", paid_in_capital="0",
                                       surplus_retained_earnings="0", capital_exemption="0",
                                       assessed_property_by_county=[]))
        self.assertEqual(result["lines"]["18"], Decimal("101000"))

    def test_negative_retained_earnings_reduce_capital(self):
        result = compute_83_110(**dict(BASE, surplus_retained_earnings="-50000",
                                       assessed_property_by_county=[]))
        self.assertEqual(result["lines"]["8"], Decimal("150000"))
        self.assertEqual(result["lines"]["18"], Decimal("100000"))

    def test_multistate_inputs_are_required_and_ratio_must_reconcile(self):
        with self.assertRaisesRegex(MississippiFranchiseCapitalError, "lines 9A"):
            compute_83_110(**dict(BASE, is_100_percent_mississippi=False))
        with self.assertRaisesRegex(MississippiFranchiseCapitalError, "cannot exceed"):
            compute_83_110(**dict(BASE, is_100_percent_mississippi=False,
                                  mississippi_property="200", everywhere_property="100",
                                  mississippi_gross_receipts="0", everywhere_gross_receipts="0"))

    def test_assessed_county_rows_are_validated(self):
        with self.assertRaisesRegex(MississippiFranchiseCapitalError, "unique"):
            compute_83_110(**dict(BASE, assessed_property_by_county=[
                {"county_code": "25", "real_property": "0", "personal_property": "0"},
                {"county_code": "25", "real_property": "0", "personal_property": "0"}]))

    def test_source_form_and_instructions_match_pinned_2025_pdfs(self):
        if not ROOT.exists():
            self.skipTest("Mississippi 2025 reference directory unavailable")
        self.assertEqual(hashlib.sha256((ROOT / FORM).read_bytes()).hexdigest(), FORM_SHA256)
        self.assertEqual(hashlib.sha256((ROOT / INSTRUCTIONS).read_bytes()).hexdigest(), INSTRUCTIONS_SHA256)


if __name__ == "__main__":
    unittest.main()
