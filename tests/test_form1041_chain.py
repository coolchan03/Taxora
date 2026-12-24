"""Tests for taxora/form1041_chain.py. Synthetic values only.

Printed-line anchors: f1041--2025.pdf page 1 lines 1-23; Schedule B lines 1-15 (page 2);
Schedule G Part I line 1a/9 (page 2-3). Tax Rate Schedule and exemption amounts:
i1041--2025.pdf (Schedule G line 1a; Line 21 instructions; Line 23 instructions).
"""
import unittest
from decimal import Decimal

from taxora.form1041_chain import (
    compute_page1, schedule_b, schedule_d_tax_worksheet, schedule_g_tax, exemption_for,
    qualified_dividends_worksheet, rate_tax,
)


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

    def test_form4970_tax_is_included_as_schedule_g_line8(self):
        r = page1(interest="1000.00", other_schedule_g_taxes="25.00")
        self.assertEqual(r["24"], Decimal("115.00"))

    def test_missing_input_is_refused(self):
        with self.assertRaises(ValueError):
            page1(interest=None)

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

    def test_capital_gain_refused_without_schedule_d_amounts(self):
        with self.assertRaises(ValueError):
            schedule_g_tax(taxable_income="5000.00", capital_gain="100.00")

    def test_schedule_d_worksheet_hand_checked_15pct_gain(self):
        # TI 20000; 18a col(2) = 19 col(2) = 5000 (15% gain). Worksheet line 42 = 135 + 820 + 3549.50 = 4504.50.
        self.assertEqual(schedule_d_tax_worksheet(
            taxable_income="20000.00", qualified_dividends="0.00", sd_18a_col2="5000.00",
            sd_18b_col2="0.00", sd_18c_col2="0.00", sd_19_col2="5000.00"), Decimal("4504.50"))

    def test_schedule_d_worksheet_no_gain_is_regular_tax(self):
        self.assertEqual(schedule_d_tax_worksheet(
            taxable_income="20000.00", qualified_dividends="0.00", sd_18a_col2="0.00",
            sd_18b_col2="0.00", sd_18c_col2="0.00", sd_19_col2="0.00"), Decimal("5386.50"))

    def test_schedule_d_worksheet_blank_input_refused(self):
        with self.assertRaises(ValueError):
            schedule_d_tax_worksheet(taxable_income="20000.00", qualified_dividends="0.00",
                                     sd_18a_col2=None, sd_18b_col2="0.00", sd_18c_col2="0.00",
                                     sd_19_col2="0.00")

    def test_schedule_g_uses_worksheet_when_schedule_d_given(self):
        r = schedule_g_tax(taxable_income="20000.00", capital_gain="5000.00", schedule_d=dict(
            sd_18a_col2="5000.00", sd_18b_col2="0.00", sd_18c_col2="0.00", sd_19_col2="5000.00"))
        self.assertEqual(r["1a"], Decimal("4504.50"))

    def test_qualified_dividends_worksheet_zero_band_and_investment_interest(self):
        # Worksheet lines 1-23 (i1041--2025.pdf). TI 2000, QD 1000, no investment interest:
        # line 6 = 2000, line 7 = 1000, line 8 = 1000 (0% band), line 9 = 1000, line 10 = 0,
        # line 15 = 0, line 19 = 0, line 20 = tax(line 5 = 1000), line 22 = tax(2000); line 23 = min(21, 22).
        self.assertEqual(qualified_dividends_worksheet(taxable_income="2000.00",
                                                       qualified_dividends="1000.00"),
                         min(rate_tax(Decimal("1000.00")), rate_tax(Decimal("2000.00"))))
        # Form 4952 line 4g (amount elected to include in investment income, from lines 4b and 4e)
        # reduces qualified dividends on worksheet line 4 (i1041--2025.pdf QDTW line 3).
        # TI 20000, QD 5000, interest 5000: line 4 = 0, line 5 = 20000 (all ordinary), line 9 = 0.
        self.assertEqual(qualified_dividends_worksheet(taxable_income="20000.00",
                                                       qualified_dividends="5000.00",
                                                       investment_interest_4952="5000.00"),
                         rate_tax(Decimal("20000.00")))

    def test_qualified_dividends_worksheet_hand_checked(self):
        # Hand-worked worksheet: TI 20000, QD 5000. Line 15 = 135, line 19 = 820,
        # line 20 = tax(15000) = 3549.50, line 21 = 4504.50; line 22 = tax(20000) = 5386.50.
        self.assertEqual(schedule_g_tax(taxable_income="20000.00",
                                        qualified_dividends_estate="5000.00")["1a"],
                         Decimal("4504.50"))

    def test_qualified_dividends_all_in_zero_band(self):
        # TI 3000, QD 2000: qualified dividends sit in the 0% band (line 8 = 2000); the
        # ordinary 1000 (line 5) is taxed at 10% on the 2025 rate schedule = 100.00.
        self.assertEqual(schedule_g_tax(taxable_income="3000.00",
                                        qualified_dividends_estate="2000.00")["1a"],
                         Decimal("100.00"))

    def test_qualified_dividends_never_exceed_regular_tax(self):
        qd = schedule_g_tax(taxable_income="20000.00", qualified_dividends_estate="5000.00")["1a"]
        regular = schedule_g_tax(taxable_income="20000.00")["1a"]
        self.assertLessEqual(qd, regular)

    def test_schedule_g_line8_increases_total_tax(self):
        out = schedule_g_tax(taxable_income="5000.00", other_schedule_g_taxes="25.00")
        self.assertEqual(out["1a"], Decimal("759.00"))
        self.assertEqual(out["8"], Decimal("25.00"))
        self.assertEqual(out["9"], Decimal("784.00"))

    def test_qualified_dividends_cannot_exceed_ordinary_dividends(self):
        with self.assertRaises(ValueError):
            page1(ordinary_dividends="100.00", qualified_dividends_estate="150.00")

    def test_page1_refuses_tax_when_capital_gain_present(self):
        with self.assertRaises(ValueError):
            page1(interest="10000.00", capital_gain="50.00")


if __name__ == "__main__":
    unittest.main()


class Section691cReductionTests(unittest.TestCase):
    """i1041sd 2025 Part V Line 26: the part of the line 19 section 691(c) deduction attributable
    to qualified dividends received as income in respect of a decedent reduces line 2b(2) for
    the tax. Estate: interest 10,000, qualified dividends 10,000, line 19 2,000, exemption 600:
    line 23 = 17,400.
    Without the reduction: 7,400 ordinary = 1,335; 3,250 at 0%, 8,500 at 15% = 1,275 and 1,500
    at 20% = 300; tax 2,910.
    With 2,000 attributed to the dividends: 8,000 qualified, 9,400 ordinary = 1,815; 6,500 at
    15% = 975; 1,500 at 20% = 300; tax 3,090."""

    def estate(self, **kw):
        return page1(entity_type="decedent_estate", interest="10000",
                     ordinary_dividends="10000", qualified_dividends_estate="10000",
                     estate_tax_deduction="2000", **kw)

    def test_reduction_raises_the_tax(self):
        self.assertEqual(self.estate()["24"], Decimal("2910.00"))
        r = self.estate(section_691c_qualified_dividends="2000")
        self.assertEqual((r["23"], r["24"]), (Decimal("17400.00"), Decimal("3090.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 19"):
            self.estate(section_691c_qualified_dividends="2000.01")
        with self.assertRaisesRegex(ValueError, "Schedule D"):
            self.estate(section_691c_capital_gain="100")
