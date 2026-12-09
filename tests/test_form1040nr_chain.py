"""Form 1040-NR (2025) income lines 1-8, line 9 effectively connected income split, 10, 11a, 11b.

Synthetic amounts only. Pinned text: f1040nr--2025.pdf, sha256 aa1c0523...b478c7a, pages 1-2.
Printed lines: 1z = 1a..1h; 9 = 1z + 2b + 3b + 4b + 5b + 7a + 8 (effectively connected only);
11a = 9 - 10; 11b = 11a. Refused: treaty-exempt line 1k, reserved line 6, withholding inputs.
"""
import unittest
from decimal import Decimal

from taxora.form1040nr_chain import compute_income, review_record
from taxora.diagnostics import DiagnosticError


WAGES = dict(
    w2_wages="50000.00", household_wages="0.00", unreported_tips="0.00",
    medicaid_waiver="0.00", dependent_care="0.00", adoption_benefits="0.00",
    form_8919_wages="0.00", other_earned="0.00",
)

BASE = dict(
    **WAGES,
    treaty_exempt_1k="0.00",
    reserved_line_6="0.00",
    taxable_interest="1000.00",
    ordinary_dividends="2000.00",
    ira_taxable="0.00",
    pensions_taxable="0.00",
    capital_gain="0.00",
    schedule1_line8="0.00",
    adjustments_line10="0.00",
    eci_split=dict(taxable_interest="1000.00", ordinary_dividends="2000.00",
                   ira_taxable="0.00", pensions_taxable="0.00", capital_gain="0.00",
                   schedule1_line8="0.00"),
)


class Form1040NRIncomeTests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"inputs":BASE})
        self.assertEqual(result["9"],Decimal("53000.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"inputs":BASE,"extra":{}})
    def test_line_1z_adds_only_lines_1a_through_1h(self):
        args = dict(BASE, household_wages="100.00", unreported_tips="200.00",
                    medicaid_waiver="300.00", dependent_care="400.00",
                    adoption_benefits="500.00", form_8919_wages="600.00",
                    other_earned="700.00")
        r = compute_income(**args)
        self.assertEqual(r["1z"], Decimal("52800.00"))

    def test_line_9_is_effectively_connected_total(self):
        r = compute_income(**BASE)
        # 1z 50000 + 2b-equivalent interest 1000 + ordinary dividends 2000 (3b)
        self.assertEqual(r["9"], Decimal("53000.00"))

    def test_qualified_dividends_not_added_separately(self):
        args = dict(BASE, qualified_dividends_3a="1500.00")
        r = compute_income(**args)
        self.assertEqual(r["9"], Decimal("53000.00"))

    def test_eci_split_excludes_non_effectively_connected_portion(self):
        args = dict(BASE, eci_split=dict(BASE["eci_split"], taxable_interest="400.00"))
        r = compute_income(**args)
        self.assertEqual(r["9"], Decimal("52400.00"))  # 1z 50000 + ECI interest 400 + dividends 2000
        self.assertEqual(r["non_effectively_connected"], Decimal("600.00"))

    def test_split_larger_than_total_is_refused(self):
        args = dict(BASE, eci_split=dict(BASE["eci_split"], taxable_interest="1000.01"))
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**args)
        self.assertEqual(raised.exception.diagnostic.line, "2b")

    def test_split_missing_for_income_item_is_refused(self):
        split = dict(BASE["eci_split"])
        del split["capital_gain"]
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**dict(BASE, eci_split=split))
        self.assertEqual(raised.exception.diagnostic.line, "7a")

    def test_treaty_exempt_line_1k_is_refused_when_claimed(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**dict(BASE, treaty_exempt_1k="250.00"))
        self.assertEqual(raised.exception.diagnostic.form, "Form 1040-NR")
        self.assertEqual(raised.exception.diagnostic.line, "1k")

    def test_reserved_line_6_is_refused_when_nonzero(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**dict(BASE, reserved_line_6="10.00"))
        self.assertEqual(raised.exception.diagnostic.line, "6")

    def test_withholding_inputs_are_not_accepted(self):
        with self.assertRaises(TypeError):
            compute_income(**dict(BASE, federal_withholding="1000.00"))

    def test_missing_required_input_is_refused(self):
        args = dict(BASE, w2_wages=None)
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**args)
        self.assertEqual(raised.exception.diagnostic.line, "1a")

    def test_adjusted_gross_income_subtracts_line_10(self):
        r = compute_income(**dict(BASE, adjustments_line10="3000.00"))
        self.assertEqual(r["11a"], Decimal("50000.00"))
        self.assertEqual(r["11b"], Decimal("50000.00"))

    def test_small_adjustment_reduces_agi_exactly(self):
        r = compute_income(**dict(BASE, adjustments_line10="0.10"))
        self.assertEqual(r["11a"], Decimal("52999.90"))

    def test_decimal_cents_are_exact(self):
        r = compute_income(**dict(BASE, w2_wages="0.10", taxable_interest="0.20",
                                  ordinary_dividends="0.00",
                                  eci_split=dict(BASE["eci_split"], taxable_interest="0.20",
                                                 ordinary_dividends="0.00")))
        self.assertEqual(r["9"], Decimal("0.30"))

    def test_invalid_money_amount_is_a_diagnostic(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_income(**dict(BASE, taxable_interest="1000.001"))
        self.assertEqual(raised.exception.diagnostic.line, "2b")


if __name__ == "__main__":
    unittest.main()
