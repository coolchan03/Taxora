"""Form 1040-NR (2025) income lines 1-8, line 9 effectively connected income split, 10, 11a, 11b.

Synthetic amounts only. Pinned text: f1040nr--2025.pdf, sha256 aa1c0523...b478c7a, pages 1-2.
Printed lines: 1z = 1a..1h; 9 = 1z + 2b + 3b + 4b + 5b + 7a + 8 (effectively connected only);
11a = 9 - 10; 11b = 11a. Refused: treaty-exempt line 1k, reserved line 6, withholding inputs.
"""
import unittest
from decimal import Decimal

from taxora.form1040nr_chain import compute_income, compute_return, review_record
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


class Form1040NRTaxableIncomeTests(unittest.TestCase):
    @staticmethod
    def deductions(**changes):
        data = {
            "line12": "10000.00", "line12_kind": "itemized",
            "india_standard_eligible_reviewed": False,
            "line13a": "0.00", "qbi_eligibility_reviewed": True,
            "line13b": "0.00", "entity_type": "individual",
            "line13c": "0.00", "line13c_reviewed": True,
        }
        data.update(changes)
        return data

    def test_computes_lines_12_through_15_from_reviewed_income(self):
        result = compute_return(BASE, self.deductions(line12="12000.00", line13a="2000.00",
                                                      line13c="500.00"))
        self.assertEqual(result["lines"]["11b"], Decimal("53000.00"))
        self.assertEqual(result["lines"]["14"], Decimal("14500.00"))
        self.assertEqual(result["lines"]["15"], Decimal("38500.00"))

    def test_taxable_income_is_zero_when_deductions_exceed_agi(self):
        result = compute_return(BASE, self.deductions(line12="60000.00"))
        self.assertEqual(result["lines"]["15"], Decimal("0.00"))

    def test_standard_deduction_requires_reviewed_india_treaty_eligibility(self):
        data = self.deductions(line12_kind="india_standard", line12="15750.00",
                               india_standard_eligible_reviewed=True)
        result = compute_return(BASE, data)
        self.assertEqual(result["lines"]["12"], Decimal("15750.00"))
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(line12_kind="india_standard",
                                                  india_standard_eligible_reviewed=False))
        self.assertEqual(raised.exception.diagnostic.line, "12")

    def test_individual_cannot_claim_estate_or_trust_exemption(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(line13b="600.00"))
        self.assertEqual(raised.exception.diagnostic.line, "13b")

    @staticmethod
    def tax_inputs(**changes):
        data = {"filing_status": "single", "filing_status_reviewed": True,
                "qualified_dividends": "0.00", "unsupported_tax_forms_absent_reviewed": True}
        data.update(changes)
        return data

    def test_calculates_line16_with_pinned_2025_tax_table(self):
        result = compute_return(BASE, self.deductions(), tax=self.tax_inputs())
        from taxora.individual_regular_tax import ordinary_tax
        expected, _ = ordinary_tax(4300000, "single")
        self.assertEqual(result["lines"]["16"], Decimal(expected) / 100)
        self.assertEqual(result["tax_trace"]["method"], "irs_tax_table")

    def test_calculates_qualified_dividend_tax_using_reviewed_eci_amount(self):
        income = dict(BASE, ordinary_dividends="2000.00",
                      eci_split=dict(BASE["eci_split"], ordinary_dividends="2000.00"))
        result = compute_return(income, self.deductions(),
                                tax=self.tax_inputs(qualified_dividends="1000.00"))
        self.assertEqual(result["lines"]["3a"], Decimal("1000.00"))
        self.assertEqual(result["tax_trace"]["method"], "qualified_dividends_capital_gain_tax_worksheet")

    def test_refuses_line16_when_unconnected_capital_gain_worksheet_is_needed(self):
        income = dict(BASE, capital_gain="1000.00",
                      eci_split=dict(BASE["eci_split"], capital_gain="1000.00"))
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(income, self.deductions(), tax=self.tax_inputs())
        self.assertEqual(raised.exception.diagnostic.line, "16")

    def test_refuses_unreviewed_filing_status_or_special_tax_scope(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(),
                           tax=self.tax_inputs(filing_status_reviewed=False))
        self.assertEqual(raised.exception.diagnostic.line, "16")

    def test_estate_or_trust_uses_separate_tax_rate_schedule(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(entity_type="trust"), tax=self.tax_inputs())
        self.assertEqual(raised.exception.diagnostic.line, "16")

    @staticmethod
    def settlement_inputs(**changes):
        data = {"line17": "0.00", "line19": "0.00", "line20": "0.00",
                "line23a": "0.00", "line23b": "0.00", "line23c": "0.00",
                "line25a": "5000.00", "line25b": "0.00", "line25c": "0.00",
                "line25e": "0.00", "line25f": "0.00", "line25g": "0.00",
                "line26": "0.00", "line27": "0.00", "line28": "0.00",
                "line29": "0.00", "line30": "0.00", "line31": "0.00",
                "line35a": "75.00", "line36": "0.00", "line38": "0.00"}
        data.update(changes)
        return data

    def test_calculates_total_tax_payments_and_refund(self):
        result = compute_return(BASE, self.deductions(), tax=self.tax_inputs(),
                                settlement=self.settlement_inputs())
        self.assertEqual(result["lines"]["24"], Decimal("4925.00"))
        self.assertEqual(result["lines"]["33"], Decimal("5000.00"))
        self.assertEqual(result["lines"]["34"], Decimal("75.00"))
        self.assertEqual(result["lines"]["35a"], Decimal("75.00"))
        self.assertEqual(result["lines"]["37"], Decimal("0.00"))

    def test_calculates_amount_due_without_refund(self):
        result = compute_return(BASE, self.deductions(), tax=self.tax_inputs(),
                                settlement=self.settlement_inputs(
                                    line25a="1000.00", line35a="0.00"))
        self.assertEqual(result["lines"]["33"], Decimal("1000.00"))
        self.assertEqual(result["lines"]["34"], Decimal("0.00"))
        self.assertEqual(result["lines"]["37"], Decimal("3925.00"))

    def test_refuses_refund_and_carryforward_above_overpayment(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(), tax=self.tax_inputs(),
                           settlement=self.settlement_inputs(line35a="400.00"))
        self.assertEqual(raised.exception.diagnostic.line, "35a/36")

    def test_refuses_nonzero_reserved_payment_line(self):
        with self.assertRaises(DiagnosticError) as raised:
            compute_return(BASE, self.deductions(), tax=self.tax_inputs(),
                           settlement=self.settlement_inputs(line27="1.00"))
        self.assertEqual(raised.exception.diagnostic.line, "27")


if __name__ == "__main__":
    unittest.main()
