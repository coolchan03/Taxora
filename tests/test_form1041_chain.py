"""Tests for taxora/form1041_chain.py. Synthetic values only.

Printed-line anchors: f1041--2025.pdf page 1 lines 1-23; Schedule B lines 1-15 (page 2);
Schedule G Part I line 1a/9 (page 2-3). Tax Rate Schedule and exemption amounts:
i1041--2025.pdf (Schedule G line 1a; Line 21 instructions; Line 23 instructions).
"""
import unittest
from decimal import Decimal

from taxora.form1041_chain import compute_page1, review_record, schedule_b, schedule_g_tax, exemption_for
from taxora.diagnostics import DiagnosticError
from taxora.source_registry import require_verified


ZERO = "0.00"

PAGE1_BASE = dict(
    entity_type="other_trust",
    interest=ZERO, ordinary_dividends=ZERO, qualified_dividends_beneficiaries=ZERO,
    qualified_dividends_estate=ZERO, business_income=ZERO, capital_gain=ZERO,
    rents_royalties=ZERO, farm_income=ZERO, ordinary_gain=ZERO, other_income=ZERO,
    interest_expense=ZERO, taxes=ZERO, fiduciary_fees=ZERO, charitable=ZERO,
    attorney_accountant_fees=ZERO, other_deductions=ZERO, nol_deduction=ZERO,
    estate_tax_deduction=ZERO, qbi_deduction=ZERO, inversion_gain=ZERO,
    excess_inclusions=ZERO, other_schedule_g_taxes=ZERO,
    no_distributions=True,
)

SCHEDULE_B_BASE = dict(
    adjusted_total_income="6000.00", tax_exempt_interest="0.00", net_gain_schedule_d="0.00",
    schedule_a_line4="0.00", schedule_a_line5="0.00", page1_line4_gain="0.00",
    accounting_income="6000.00", required_current="0.00", other_distributions="0.00",
    tax_exempt_in_distributions="0.00",
)


def page1(**overrides):
    args = dict(PAGE1_BASE)
    args.update(overrides)
    return compute_page1(**args)


class Form1041PageOneTests(unittest.TestCase):
    def test_form1041_and_schedule_d_tax_sources_are_verified(self):
        self.assertEqual(require_verified("f1041", 2025).sha256,
                         "95540fbdb580102735b89866554bb0b556d37f3e6c8781c677c8398db7908c10")
        self.assertEqual(require_verified("i1041", 2025).sha256,
                         "46b0412208e267bc26c3fd1542983a9a376c2685279286f5e285773b3196ffbb")
        self.assertEqual(require_verified("f1041sd", 2025).sha256,
                         "de162bf099b473b182ff3d15dc0926bead7c1f86444ccbd669705d53db11fc3a")
        self.assertEqual(require_verified("i1041sd", 2025).sha256,
                         "edd9b0d88fac965c62da8e9ba5fb8f7ee18a90a3b57f03bac3cc6ea0fdec97c8")

    def test_review_record(self):
        result=review_record({"inputs":PAGE1_BASE})
        self.assertEqual(result["9"],Decimal("0.00"))
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(DiagnosticError):
            review_record({"inputs":PAGE1_BASE,"extra":{}})
    def test_total_income_line_9_combines_lines_1_2a_3_through_8(self):
        r = page1(interest="100.00", ordinary_dividends="200.00", business_income="300.00",
                  rents_royalties="50.00", other_income="25.00")
        self.assertEqual(r["9"], Decimal("675.00"))

    def test_deductions_line_16_and_adjusted_total_income_line_17(self):
        r = page1(interest="1000.00", interest_expense="10.00", taxes="20.00",
                  fiduciary_fees="30.00", charitable="40.00", attorney_accountant_fees="50.00",
                  other_deductions="60.00", nol_deduction="70.00")
        self.assertEqual(r["16"], Decimal("280.00"))
        self.assertEqual(r["17"], Decimal("720.00"))

    def test_taxable_income_line_23_and_tax_through_line_24(self):
        # Other trust: $100 exemption. No distribution deduction. TI 900 -> 10% = 90.00.
        r = page1(interest="1000.00", interest_expense="100.00")
        self.assertEqual(r["17"], Decimal("900.00"))
        self.assertEqual(r["21"], Decimal("100.00"))
        self.assertEqual(r["22"], Decimal("100.00"))
        self.assertEqual(r["23"], Decimal("800.00"))
        self.assertEqual(r["24"], Decimal("80.00"))

    def test_missing_input_is_refused(self):
        with self.assertRaises(ValueError):
            page1(interest=None)

    def test_non_string_amount_is_a_structured_refusal(self):
        with self.assertRaises(DiagnosticError) as ctx:
            page1(interest=1.25)
        self.assertEqual(ctx.exception.diagnostic.line, "interest")

    def test_missing_entity_type_is_refused(self):
        with self.assertRaises(ValueError):
            page1(entity_type=None)

    def test_qbi_and_estate_tax_lines_must_be_stated(self):
        args = dict(PAGE1_BASE)
        del args["qbi_deduction"]
        with self.assertRaises(ValueError):
            compute_page1(**args)

    def test_negative_line_17_gives_zero_taxable_income_and_loss_flag(self):
        r = page1(interest="10.00", taxes="500.00")
        self.assertEqual(r["17"], Decimal("-490.00"))
        self.assertEqual(r["23"], Decimal("0.00"))
        self.assertTrue(r["loss_see_instructions"])
        self.assertEqual(r["24"], Decimal("0.00"))

    def test_minimum_taxable_income_floor_from_inversion_gain(self):
        r = page1(interest="300.00", inversion_gain="500.00", excess_inclusions="0.00")
        self.assertEqual(r["23"], Decimal("500.00"))


class DistributionDeductionTests(unittest.TestCase):
    def test_schedule_b_line_15_is_smaller_of_13_and_14(self):
        # DNI 6000; required current 6000 (<= accounting income 6000); line 13 = 6000; line 14 = 6000.
        r = schedule_b(**dict(SCHEDULE_B_BASE, required_current="6000.00"))
        self.assertEqual(r["7"], Decimal("6000.00"))
        self.assertEqual(r["15"], Decimal("6000.00"))

    def test_schedule_b_dni_floored_at_zero(self):
        r = schedule_b(**dict(SCHEDULE_B_BASE, adjusted_total_income="-500.00",
                              required_current="100.00", accounting_income="500.00"))
        self.assertEqual(r["7"], Decimal("0.00"))
        self.assertEqual(r["15"], Decimal("0.00"))

    def test_schedule_b_refuses_when_total_distributions_exceed_accounting_income(self):
        # Line 11 > line 8 requires accumulation distribution analysis (Schedule J); refuse.
        with self.assertRaises(ValueError):
            schedule_b(**dict(SCHEDULE_B_BASE, required_current="5000.00",
                              other_distributions="2000.00", accounting_income="6000.00"))

    def test_schedule_b_refuses_missing_support_line(self):
        args = dict(SCHEDULE_B_BASE)
        args["accounting_income"] = None
        with self.assertRaises(ValueError):
            schedule_b(**args)

    def test_page1_refuses_when_no_distribution_and_no_schedule_b(self):
        with self.assertRaises(ValueError):
            page1(no_distributions=False, schedule_b=None)

    def test_page1_uses_schedule_b_line_15_on_line_18(self):
        r = page1(interest="10000.00", no_distributions=False,
                  schedule_b=dict(SCHEDULE_B_BASE, required_current="6000.00",
                                  adjusted_total_income="10000.00",
                                  accounting_income="10000.00"))
        self.assertEqual(r["18"], Decimal("6000.00"))
        self.assertEqual(r["22"], Decimal("6100.00"))
        self.assertEqual(r["23"], Decimal("3900.00"))
        # 315 + 24% x (3900 - 3150) = 315 + 180 = 495.00
        self.assertEqual(r["24"], Decimal("495.00"))

    def test_page1_refuses_schedule_b_with_pooled_income_fund(self):
        with self.assertRaises(ValueError):
            page1(entity_type="pooled_income_fund", no_distributions=False,
                  schedule_b=dict(SCHEDULE_B_BASE))


class ExemptionTests(unittest.TestCase):
    def test_exemption_amounts_by_entity_type(self):
        self.assertEqual(exemption_for("decedent_estate"), Decimal("600.00"))
        self.assertEqual(exemption_for("simple_trust"), Decimal("300.00"))
        self.assertEqual(exemption_for("qualified_disability_trust"), Decimal("5100.00"))
        self.assertEqual(exemption_for("other_trust"), Decimal("100.00"))

    def test_unlisted_entity_type_is_refused(self):
        for bad in ("esbt", "grantor_type_trust", "pooled_income_fund", "unknown", None):
            with self.assertRaises(ValueError):
                exemption_for(bad)


class ScheduleGTaxTests(unittest.TestCase):
    def test_rate_table_boundaries(self):
        cases = {
            "0.00": "0.00",
            "1000.00": "100.00",
            "3150.00": "315.00",
            "3151.00": "315.24",
            "11450.00": "2307.00",
            "15650.00": "3777.00",
            "20000.00": "5386.50",
        }
        for ti, expected in cases.items():
            with self.subTest(taxable_income=ti):
                r = schedule_g_tax(taxable_income=ti)
                self.assertEqual(r["1a"], Decimal(expected))
                self.assertEqual(r["9"], Decimal(expected))

    def test_capital_gain_refused_schedule_d_needed(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", capital_gain="100.00")

    def test_schedule_d_part_v_uses_retained_long_term_gain(self):
        result = schedule_g_tax(
            taxable_income="20000.00", capital_gain="10000.00",
            schedule_d_details={
                "line18a_estate": "10000.00", "line18b_estate": "0.00",
                "line18c_estate": "0.00", "line19_estate": "10000.00",
                "line19_total": "10000.00", "form4952_line4e": "0.00",
                "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            },
        )
        self.assertEqual(result["1a"], Decimal("3664.00"))
        self.assertEqual(result["schedule_d_part_v"]["45"], Decimal("3664.00"))
        self.assertEqual(result["schedule_d_part_v"]["36"], Decimal("5900.00"))

    def test_page_one_routes_reviewed_schedule_d_and_beneficiary_dividends(self):
        details = {
            "line18a_estate": "10000.00", "line18b_estate": "0.00",
            "line18c_estate": "0.00", "line19_estate": "10000.00",
            "line19_total": "10000.00", "form4952_line4e": "0.00",
            "form4952_line4e_worksheet_amount": "0.00",
            "form4952_line4g": "0.00",
        }
        result = page1(
            interest="20000.00", ordinary_dividends="2000.00",
            qualified_dividends_beneficiaries="500.00",
            qualified_dividends_estate="1000.00", capital_gain="10000.00",
            schedule_d_details=details,
        )
        worksheet = result["schedule_g"]["schedule_d_part_v"]
        self.assertEqual(worksheet["23"], Decimal("1000.00"))
        self.assertEqual(worksheet["21"], result["23"])
        self.assertEqual(result["24"], result["schedule_g"]["9"])

    def test_schedule_d_total_gain_must_reconcile_to_form1041_line4(self):
        details = {
            "line18a_estate": "10000.00", "line18b_estate": "0.00",
            "line18c_estate": "0.00", "line19_estate": "10000.00",
            "line19_total": "9000.00", "form4952_line4e": "0.00",
            "form4952_line4e_worksheet_amount": "0.00",
            "form4952_line4g": "0.00",
        }
        with self.assertRaises(DiagnosticError):
            schedule_g_tax(taxable_income="20000.00", capital_gain="10000.00",
                           schedule_d_details=details)

    def test_schedule_d_loss_is_limited_to_three_thousand(self):
        details = {
            "line18a_estate": "0.00", "line18b_estate": "0.00",
            "line18c_estate": "0.00", "line19_estate": "-5000.00",
            "line19_total": "-5000.00", "form4952_line4e": "0.00",
            "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            "line7_total": "-1000.00", "line16_total": "-4000.00",
        }
        result = schedule_g_tax(taxable_income="10000.00", capital_gain="-3000.00",
                                schedule_d_details=details)
        self.assertEqual(result["schedule_d_capital_loss_limitation"]["20"], Decimal("-3000.00"))
        self.assertEqual(result["1a"], Decimal("1959.00"))

    def test_schedule_d_loss_line_four_must_match_limited_loss(self):
        details = {
            "line18a_estate": "0.00", "line18b_estate": "0.00",
            "line18c_estate": "0.00", "line19_estate": "-5000.00",
            "line19_total": "-5000.00", "form4952_line4e": "0.00",
            "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            "line7_total": "-1000.00", "line16_total": "-4000.00",
        }
        with self.assertRaises(DiagnosticError):
            schedule_g_tax(taxable_income="10000.00", capital_gain="-5000.00",
                           schedule_d_details=details)

    def test_page_one_calculates_schedule_d_capital_loss_carryover(self):
        result = page1(
            interest="16100.00", capital_gain="-3000.00",
            schedule_d_details={
                "line18a_estate": "0.00", "line18b_estate": "0.00",
                "line18c_estate": "0.00", "line19_estate": "-5000.00",
                "line19_total": "-5000.00", "form4952_line4e": "0.00",
                "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
                "line7_total": "-1000.00", "line16_total": "-4000.00",
            },
        )
        carryover = result["schedule_d_capital_loss_carryover"]
        self.assertEqual(result["23"], Decimal("13000.00"))
        self.assertEqual(carryover["9"], Decimal("0.00"))
        self.assertEqual(carryover["14"], Decimal("2000.00"))

    def test_schedule_d_tax_worksheet_handles_form4952_adjustment(self):
        details = {
            "line18a_estate": "10000.00", "line18b_estate": "0.00",
            "line18c_estate": "0.00", "line19_estate": "10000.00",
            "line19_total": "10000.00", "form4952_line4e": "50.00",
            "form4952_line4e_worksheet_amount": "25.00",
            "form4952_line4g": "25.00",
        }
        result = schedule_g_tax(taxable_income="20000.00", capital_gain="10000.00",
                                schedule_d_details=details)
        self.assertEqual(result["schedule_d_tax_worksheet"]["4"], Decimal("25.00"))
        self.assertEqual(result["schedule_d_tax_worksheet"]["44"], result["1a"])

    def test_schedule_d_tax_worksheet_handles_special_rate_gain(self):
        result = schedule_g_tax(
            taxable_income="20000.00", capital_gain="10000.00",
            schedule_d_details={
                "line18a_estate": "10000.00", "line18b_estate": "1000.00",
                "line18c_estate": "0.00", "line19_estate": "10000.00",
                "line19_total": "10000.00", "form4952_line4e": "0.00",
                "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            },
        )
        worksheet = result["schedule_d_tax_worksheet"]
        self.assertEqual(worksheet["32"], Decimal("1000.00"))
        self.assertEqual(worksheet["36"], Decimal("0.00"))
        self.assertEqual(result["1a"], Decimal("3754.00"))

    def test_schedule_d_tax_worksheet_applies_28_percent_collectibles_band(self):
        result = schedule_g_tax(
            taxable_income="20000.00", capital_gain="10000.00",
            schedule_d_details={
                "line18a_estate": "10000.00", "line18b_estate": "0.00",
                "line18c_estate": "5000.00", "line19_estate": "10000.00",
                "line19_total": "10000.00", "form4952_line4e": "0.00",
                "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            },
        )
        worksheet = result["schedule_d_tax_worksheet"]
        self.assertEqual(worksheet["39"], Decimal("3550.00"))
        self.assertEqual(worksheet["40"], Decimal("994.0000"))

    def test_schedule_d_worksheet_exception_uses_regular_rate_schedule(self):
        result = schedule_g_tax(
            taxable_income="20000.00", capital_gain="10000.00",
            schedule_d_details={
                "line18a_estate": "0.00", "line18b_estate": "1000.00",
                "line18c_estate": "0.00", "line19_estate": "10000.00",
                "line19_total": "10000.00", "form4952_line4e": "0.00",
                "form4952_line4e_worksheet_amount": "0.00", "form4952_line4g": "0.00",
            },
        )
        self.assertNotIn("schedule_d_tax_worksheet", result)
        self.assertEqual(result["1a"], Decimal("5386.50"))

    def test_qualified_dividends_use_worksheet_when_schedule_d_is_not_required(self):
        result = schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="1000.00",
                                schedule_d_not_required=True,
                                investment_interest_deduction="0.00")
        self.assertEqual(result["1a"], Decimal("669.00"))
        self.assertEqual(result["qualified_dividends_tax_worksheet"]["4"], Decimal("1000.00"))

    def test_qualified_dividend_worksheet_accounts_for_investment_interest(self):
        result = schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="1000.00",
                                schedule_d_not_required=True,
                                investment_interest_deduction="500.00")
        self.assertEqual(result["qualified_dividends_tax_worksheet"]["4"], Decimal("500.00"))
        self.assertEqual(result["1a"], Decimal("714.00"))

    def test_qualified_dividends_require_explicit_no_schedule_d_review(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="10.00",
                           investment_interest_deduction="0.00")

    def test_qualified_dividends_require_reviewed_investment_interest_amount(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="10.00",
                           schedule_d_not_required=True)

    def test_qualified_dividend_worksheet_refuses_negative_investment_interest(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="10.00",
                           schedule_d_not_required=True,
                           investment_interest_deduction="-1.00")

    def test_qualified_dividend_worksheet_applies_zero_fifteen_and_twenty_percent_bands(self):
        result = schedule_g_tax(taxable_income="20000.00", qualified_dividends_estate="17000.00",
                                schedule_d_not_required=True,
                                investment_interest_deduction="0.00")
        lines = result["qualified_dividends_tax_worksheet"]
        self.assertEqual(lines["8"], Decimal("250.00"))
        self.assertEqual(lines["14"], Decimal("12650.00"))
        self.assertEqual(lines["18"], Decimal("4100.00"))
        self.assertEqual(result["1a"], Decimal("3017.50"))

    def test_qualified_dividend_worksheet_refuses_negative_dividends_and_taxable_income(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", qualified_dividends_estate="-1.00",
                           schedule_d_not_required=True, investment_interest_deduction="0.00")
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="-1.00")

    def test_other_schedule_g_taxes_are_added_to_line_9(self):
        result = schedule_g_tax(taxable_income="5000.00", other_schedule_g_taxes="25.00")
        self.assertEqual(result["1a"], Decimal("759.00"))
        self.assertEqual(result["9"], Decimal("784.00"))

    def test_page_one_result_retains_schedule_g_tax_lines(self):
        result = page1(interest="1000.00", other_schedule_g_taxes="25.00")
        self.assertEqual(result["schedule_g"], {"1a": Decimal("90.00"), "9": Decimal("115.00")})

    def test_page_one_routes_retained_qualified_dividends_through_worksheet(self):
        result = page1(interest="8000.00", ordinary_dividends="1000.00",
                       qualified_dividends_estate="1000.00",
                       schedule_d_not_required=True, investment_interest_deduction="0.00")
        self.assertEqual(result["24"], Decimal("1605.00"))
        self.assertEqual(result["schedule_g"]["qualified_dividends_tax_worksheet"]["23"],
                         Decimal("1605.00"))

    def test_qualified_dividends_cannot_exceed_ordinary_dividends(self):
        with self.assertRaises(ValueError):
            page1(ordinary_dividends="100.00", qualified_dividends_estate="150.00")

    def test_page1_refuses_tax_when_capital_gain_present(self):
        with self.assertRaises(ValueError):
            page1(interest="10000.00", capital_gain="50.00")


if __name__ == "__main__":
    unittest.main()
