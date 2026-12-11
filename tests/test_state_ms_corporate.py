import unittest
from decimal import Decimal, getcontext
from taxora.diagnostics import DiagnosticError

from taxora.state_ms_corporate import (
    MSCorporateError,
    corporate_income_tax_2025,
    franchise_tax_2025,
    franchise_tax_details_2025,
    corporate_return_2025,
    net_taxable_income_2025,
    FORM_SOURCE_EVIDENCE,
    SOURCE_EVIDENCE,
)


class MSCorporateIncomeTaxTests(unittest.TestCase):
    # Form 83-100 2025 instructions: 0% first $5,000; 4% next $5,000; 5% over $10,000.
    def test_zero_at_or_below_5000(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("5000")), Decimal("0.00"))

    def test_four_percent_band(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("8000")), Decimal("120.00"))  # 3,000 x 4%

    def test_top_of_four_percent_band(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("10000")), Decimal("200.00"))  # 5,000 x 4%

    def test_five_percent_above_10000(self):
        self.assertEqual(corporate_income_tax_2025(Decimal("30000")), Decimal("1200.00"))  # 200 + 20,000 x 5%

    def test_negative_income_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            corporate_income_tax_2025(Decimal("-1"))
        self.assertIsInstance(ctx.exception, DiagnosticError)
        self.assertEqual(ctx.exception.diagnostic.form, "Mississippi Form 83-105")
        self.assertEqual(ctx.exception.diagnostic.line, "83-105 taxable income")
        self.assertTrue(ctx.exception.diagnostic.fix)

    def test_float_refused(self):
        with self.assertRaises(MSCorporateError):
            corporate_income_tax_2025(30000.0)


class MSCorporateFranchiseTaxTests(unittest.TestCase):
    # $0.75 per $1,000 (or fractional part) of capital in excess of $100,000 for tax year 2025.
    def test_minimum_tax_applies_at_or_below_100000_capital(self):
        self.assertEqual(franchise_tax_2025(Decimal("0"), Decimal("0")), Decimal("25.00"))
        self.assertEqual(franchise_tax_2025(Decimal("100000"), Decimal("100000")), Decimal("25.00"))

    def test_2025_corporate_rules_are_hash_pinned(self):
        self.assertEqual(len(SOURCE_EVIDENCE["sha256"]), 64)
        self.assertTrue(SOURCE_EVIDENCE["url"].startswith("https://www.dor.ms.gov/"))

    def test_fraction_of_thousand_rounds_up_and_minimum_applies(self):
        # excess 1 -> one fractional thousand -> 0.75, minimum $25
        self.assertEqual(franchise_tax_2025(Decimal("100001"), Decimal("0")), Decimal("25.00"))

    def test_rate_on_excess_capital(self):
        # excess 500,000 -> 500 thousands x 0.75 = 375.00
        self.assertEqual(franchise_tax_2025(Decimal("600000"), Decimal("0")), Decimal("375.00"))

    def test_fraction_thousand_counts_as_full(self):
        # excess 500,001 -> 501 thousands x 0.75 = 375.75
        self.assertEqual(franchise_tax_2025(Decimal("600001"), Decimal("0")), Decimal("375.75"))

    def test_assessed_property_value_can_be_the_larger_franchise_base(self):
        self.assertEqual(franchise_tax_2025(Decimal("150000"), Decimal("300000")), Decimal("150.00"))

    def test_short_year_proration_and_capital_exemption_precede_rounding(self):
        self.assertEqual(franchise_tax_2025(
            Decimal("600000"), Decimal("0"), months=6, capital_exemption=Decimal("100000")
        ), Decimal("75.00"))

    def test_initial_return_is_not_prorated(self):
        self.assertEqual(franchise_tax_2025(
            Decimal("600000"), Decimal("0"), months=6, initial_return=True
        ), Decimal("375.00"))

    def test_missing_assessed_property_value_is_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            franchise_tax_2025(Decimal("150000"))
        self.assertEqual(ctx.exception.diagnostic.line, "83-110 assessed property")

    def test_negative_capital_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            franchise_tax_2025(Decimal("-1"), Decimal("0"))
        self.assertEqual(ctx.exception.diagnostic.line, "83-110 line 13")

    def test_non_finite_assessed_property_is_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            franchise_tax_2025(Decimal("200000"), Decimal("NaN"))
        self.assertEqual(ctx.exception.diagnostic.line, "83-110 line 14")

    def test_invalid_short_year_period_is_refused(self):
        with self.assertRaises(MSCorporateError) as ctx:
            franchise_tax_2025(Decimal("300000"), Decimal("0"), months=13)
        self.assertEqual(ctx.exception.diagnostic.line, "83-110 line 16")

    def test_large_capital_rounding_ignores_process_precision(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            tax = franchise_tax_2025(Decimal("123456789.99"), Decimal("0"))
        finally:
            getcontext().prec = original
        # $123,456,790 rounds to $123,457 thousands; excess over the $100,000
        # exemption is 123,357 units, at $0.75 each.
        self.assertEqual(tax, Decimal("92517.75"))

    def test_form_83110_details_calculate_lines_13_through_18(self):
        result = franchise_tax_details_2025(
            Decimal("200000"), Decimal("210000"), months=6,
            capital_exemption=Decimal("10000"))
        self.assertEqual(result, {
            "13": Decimal("200000"), "14": Decimal("210000"),
            "15": Decimal("210000"), "16": Decimal("105000"),
            "17": Decimal("10000"), "18": Decimal("95000"),
            "tax": Decimal("25.00"),
        })


class MSCorporateReturnTests(unittest.TestCase):
    def test_all_2025_forms_used_by_the_calculation_are_hash_pinned(self):
        self.assertEqual(set(FORM_SOURCE_EVIDENCE), {"83-105", "83-110", "83-122", "83-125"})
        for evidence in FORM_SOURCE_EVIDENCE.values():
            self.assertEqual(len(evidence["sha256"]), 64)
            self.assertTrue(evidence["url"].startswith("https://www.dor.ms.gov/"))
            self.assertTrue(evidence["local_reference_path"].startswith("references/state-local/US-MS/2025/"))

    def test_return_computes_credits_payments_balance_due_and_carryforward(self):
        result = corporate_return_2025(
            taxable_income=Decimal("30000"), capital=Decimal("300000"),
            assessed_property_value=Decimal("300000"),
            franchise_credit=Decimal("50"), income_credit=Decimal("200"),
            prior_overpayment=Decimal("100"), estimated_payments=Decimal("500"),
            pte_credit=Decimal("0"), estimated_tax_penalty=Decimal("10"),
            interest=Decimal("5"), late_payment_penalty=Decimal("3"),
            late_filing_penalty=Decimal("0"), overpayment_to_next_year=Decimal("0"),
        )
        self.assertEqual(result["lines"]["4"], Decimal("100.00"))
        self.assertEqual(result["lines"]["8"], Decimal("1000.00"))
        self.assertEqual(result["lines"]["9"], Decimal("1100.00"))
        self.assertEqual(result["lines"]["13"], Decimal("600.00"))
        self.assertEqual(result["lines"]["19"], Decimal("518.00"))

    def test_return_computes_overpayment_and_refunds_remainder(self):
        result = corporate_return_2025(
            taxable_income=Decimal("5000"), capital=Decimal("0"),
            assessed_property_value=Decimal("0"),
            franchise_credit=Decimal("0"), income_credit=Decimal("0"),
            prior_overpayment=Decimal("100"), estimated_payments=Decimal("0"),
            pte_credit=Decimal("0"), estimated_tax_penalty=Decimal("10"),
            interest=Decimal("0"), late_payment_penalty=Decimal("0"),
            late_filing_penalty=Decimal("0"), overpayment_to_next_year=Decimal("25"),
        )
        self.assertEqual(result["lines"]["20"], Decimal("65.00"))
        self.assertEqual(result["lines"]["21"], Decimal("25"))
        self.assertEqual(result["lines"]["22"], Decimal("40.00"))

    def test_return_settlement_arithmetic_ignores_process_precision(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = corporate_return_2025(
                taxable_income=Decimal("30000"), capital=Decimal("300000"),
                assessed_property_value=Decimal("300000"), franchise_credit=Decimal("50"),
                income_credit=Decimal("200"), prior_overpayment=Decimal("123456789.99"),
                estimated_payments=Decimal("0"), pte_credit=Decimal("0"),
                estimated_tax_penalty=Decimal("0"), interest=Decimal("0"),
                late_payment_penalty=Decimal("0"), late_filing_penalty=Decimal("0"),
                overpayment_to_next_year=Decimal("0"),
            )
        finally:
            getcontext().prec = original
        self.assertEqual(result["lines"]["14"], Decimal("-123455689.99"))

    def test_credits_are_limited_to_each_tax_liability(self):
        result = corporate_return_2025(
            taxable_income=Decimal("5000"), capital=Decimal("0"),
            assessed_property_value=Decimal("0"),
            franchise_credit=Decimal("100"), income_credit=Decimal("100"),
            prior_overpayment=Decimal("0"), estimated_payments=Decimal("0"),
            pte_credit=Decimal("0"), estimated_tax_penalty=Decimal("0"),
            interest=Decimal("0"), late_payment_penalty=Decimal("0"),
            late_filing_penalty=Decimal("0"), overpayment_to_next_year=Decimal("0"),
        )
        self.assertEqual(result["lines"]["4"], Decimal("0.00"))
        self.assertEqual(result["lines"]["8"], Decimal("0.00"))

    def test_return_refuses_overpayment_carryforward_above_line20(self):
        with self.assertRaises(MSCorporateError) as ctx:
            corporate_return_2025(
                taxable_income=Decimal("5000"), capital=Decimal("0"),
                assessed_property_value=Decimal("0"),
                franchise_credit=Decimal("0"), income_credit=Decimal("0"),
                prior_overpayment=Decimal("0"), estimated_payments=Decimal("0"),
                pte_credit=Decimal("0"), estimated_tax_penalty=Decimal("0"),
                interest=Decimal("0"), late_payment_penalty=Decimal("0"),
                late_filing_penalty=Decimal("0"), overpayment_to_next_year=Decimal("1"),
            )
        self.assertEqual(ctx.exception.diagnostic.line, "83-105 line 21")


class MSNetTaxableIncomeTests(unittest.TestCase):
    @staticmethod
    def inputs():
        return {
            "federal_taxable_income": Decimal("100000"),
            "state_income_taxes": Decimal("0"),
            "other_state_interest": Decimal("0"),
            "depletion_excess": Decimal("0"),
            "federal_capital_loss": Decimal("0"),
            "federal_special_depreciation": Decimal("0"),
            "other_additions": Decimal("0"),
            "us_obligation_interest": Decimal("0"),
            "credit_wage_reduction": Decimal("0"),
            "flow_through_income": Decimal("0"),
            "contracting_mineral_income": Decimal("0"),
            "state_depreciation_difference": Decimal("0"),
            "other_deductions": Decimal("0"),
            "all_income_mississippi": True,
            "nonbusiness_income_adjustment": Decimal("0"),
            "apportionment_ratio": None,
            "nonbusiness_income_mississippi": Decimal("0"),
            "flow_through_income_mississippi": Decimal("0"),
            "contracting_mineral_income_mississippi": Decimal("0"),
            "credit_adjustments": Decimal("0"),
            "capital_loss_deduction": Decimal("0"),
            "other_mississippi_adjustments": Decimal("0"),
            "nol_deduction": Decimal("0"),
            "income_exemption": Decimal("0"),
        }

    def test_wholly_mississippi_return_calculates_lines_8_16_20_and_30(self):
        data = self.inputs()
        data.update({"federal_taxable_income": Decimal("100000"),
                     "state_income_taxes": Decimal("5000"),
                     "us_obligation_interest": Decimal("1000"),
                     "credit_wage_reduction": Decimal("2000"),
                     "capital_loss_deduction": Decimal("1000"),
                     "other_mississippi_adjustments": Decimal("500"),
                     "nol_deduction": Decimal("10000")})
        result = net_taxable_income_2025(data)
        self.assertEqual(result["lines"]["8"], Decimal("5000"))
        self.assertEqual(result["lines"]["15"], Decimal("3000"))
        self.assertEqual(result["lines"]["16"], Decimal("102000"))
        self.assertEqual(result["lines"]["20"], Decimal("102000"))
        self.assertEqual(result["lines"]["27"], Decimal("103500"))
        self.assertEqual(result["lines"]["30"], Decimal("93500"))

    def test_multistate_return_apportions_business_income_and_allocates_nonbusiness(self):
        data = self.inputs()
        data.update({"all_income_mississippi": False,
                     "nonbusiness_income_adjustment": Decimal("20000"),
                     "apportionment_ratio": Decimal("0.50"),
                     "nonbusiness_income_mississippi": Decimal("5000"),
                     "flow_through_income_mississippi": Decimal("1000"),
                     "credit_adjustments": Decimal("500"),
                     "nol_deduction": Decimal("1000")})
        result = net_taxable_income_2025(data)
        self.assertEqual(result["lines"]["16"], Decimal("100000"))
        self.assertEqual(result["lines"]["18"], Decimal("80000"))
        self.assertEqual(result["lines"]["20"], Decimal("40000"))
        self.assertEqual(result["lines"]["27"], Decimal("46500"))
        self.assertEqual(result["lines"]["30"], Decimal("45500"))

    def test_negative_net_income_is_reported_but_zero_nol_is_allowed(self):
        data = self.inputs()
        data["federal_taxable_income"] = Decimal("-1000")
        result = net_taxable_income_2025(data)
        self.assertEqual(result["lines"]["30"], Decimal("-1000"))

    def test_nol_deduction_cannot_exceed_positive_line27_income(self):
        data = self.inputs()
        data["nol_deduction"] = Decimal("100001")
        with self.assertRaises(MSCorporateError) as ctx:
            net_taxable_income_2025(data)
        self.assertEqual(ctx.exception.diagnostic.line, "83-122 line 28")

    def test_multistate_apportionment_ratio_outside_zero_to_one_is_refused(self):
        data = self.inputs()
        data.update({"all_income_mississippi": False,
                     "apportionment_ratio": Decimal("1.01")})
        with self.assertRaises(MSCorporateError) as ctx:
            net_taxable_income_2025(data)
        self.assertEqual(ctx.exception.diagnostic.line, "83-122 line 19")

    def test_whole_dollar_and_apportionment_arithmetic_ignore_process_precision(self):
        data = self.inputs()
        data.update({"federal_taxable_income": Decimal("123456789.99"),
                     "state_income_taxes": Decimal("0.50"),
                     "all_income_mississippi": False,
                     "nonbusiness_income_adjustment": Decimal("1234.50"),
                     "apportionment_ratio": Decimal("0.123456789012"),
                     "other_mississippi_adjustments": Decimal("0.50")})
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = net_taxable_income_2025(data)
        finally:
            getcontext().prec = original
        self.assertEqual(result["lines"]["1"], Decimal("123456790"))
        self.assertEqual(result["lines"]["8"], Decimal("1"))
        self.assertEqual(result["lines"]["20"], Decimal("15241427"))

    def test_income_tax_band_arithmetic_ignores_process_precision(self):
        original = getcontext().prec
        try:
            getcontext().prec = 6
            result = corporate_income_tax_2025(Decimal("123456789.99"))
        finally:
            getcontext().prec = original
        self.assertEqual(result, Decimal("6172539.50"))


if __name__ == "__main__":
    unittest.main()
