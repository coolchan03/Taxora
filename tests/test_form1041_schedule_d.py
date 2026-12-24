"""Schedule D (Form 1041) 2025 Parts I-V and the Capital Loss Carryover Worksheet
(taxora/form1041_schedule_d.py) and its use on Form 1041 page 1. Synthetic values, hand-checked.

Sources: f1041sd--2025.pdf Parts I-V (0% band $3,250, 15% band $15,900, $3,000 loss limit);
i1041sd--2025.pdf line 17/18a column (1) rules, Capital Loss Carryover Worksheet lines 1-14,
Part V and Schedule D Tax Worksheet conditions; i1041--2025.pdf Schedule G line 1a and the 2025
Tax Rate Schedule.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_chain import compute_page1, schedule_d_tax_worksheet
from taxora.form1041_schedule_d import (capital_loss_carryover, part_v, schedule_d,
                                        tax_line_1a)
from tests.test_form1041_chain import PAGE1_BASE


def gain_case(**kw):
    args = dict(short_rows={"1a": {"d": "10000", "e": "12000"}},
                long_rows={"8a": {"d": "50000", "e": "30000"}},
                long_amounts={"13": "1500"}, long_carryover="2000",
                beneficiaries_18a="5000")
    args.update(kw)
    return schedule_d(**args)


def loss_case():
    return schedule_d(short_rows={"1b": {"d": "5000", "e": "9000", "g": "0"}},
                      long_rows={"8b": {"d": "2000", "e": "3500"}})


class PartsOneToFour(unittest.TestCase):
    def test_netting_and_column_split(self):
        sd = gain_case()
        # Line 7: 10,000 - 12,000 = -2,000. Line 16: 20,000 + 1,500 - 2,000 = 19,500.
        self.assertEqual((sd["7"], sd["16"]), (D("-2000.00"), D("19500.00")))
        p3 = sd["part3"]
        self.assertEqual((p3["17"]["1"], p3["17"]["2"]), (D("0.00"), D("-2000.00")))
        self.assertEqual((p3["18a"]["1"], p3["18a"]["2"]), (D("5000.00"), D("14500.00")))
        self.assertEqual((p3["19"]["1"], p3["19"]["2"], p3["19"]["3"]),
                         (D("5000.00"), D("12500.00"), D("17500.00")))
        self.assertEqual((sd["20"], sd["page1_line4"]), (D("0.00"), D("17500.00")))

    def test_form8949_adjustment_column_g(self):
        sd = schedule_d(long_rows={"8b": {"d": "1000", "e": "600", "g": "-50"}})
        self.assertEqual(sd["8b"]["h"], D("350.00"))

    def test_loss_limited_to_3000(self):
        sd = loss_case()
        # -4,000 short and -1,500 long: line 19 col (3) -5,500, line 20 3,000.
        self.assertEqual((sd["part3"]["19"]["3"], sd["20"], sd["page1_line4"]),
                         (D("-5500.00"), D("3000.00"), D("-3000.00")))

    def test_small_loss_is_allowed_whole(self):
        sd = schedule_d(short_amounts={"5": "-1200"})
        self.assertEqual((sd["20"], sd["page1_line4"]), (D("1200.00"), D("-1200.00")))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "column \\(g\\)"):
            schedule_d(short_rows={"1a": {"d": "1", "e": "0", "g": "1"}})
        with self.assertRaisesRegex(ValueError, "must be zero"):
            schedule_d(short_rows={"1a": {"d": "1", "e": "5"}}, beneficiaries_17="1")
        with self.assertRaisesRegex(ValueError, "more than the total"):
            gain_case(beneficiaries_18a="19500.01")
        with self.assertRaisesRegex(ValueError, "can't be a loss"):
            gain_case(beneficiaries_18a="-1")
        with self.assertRaisesRegex(ValueError, "negative"):
            schedule_d(long_amounts={"13": "-1"})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            schedule_d(short_rows={"8a": {"d": "1", "e": "0"}})
        with self.assertRaisesRegex(ValueError, "Missing"):
            schedule_d(long_rows={"9": {"d": "1"}})


class CarryoverWorksheet(unittest.TestCase):
    def test_short_and_long_carryover(self):
        w = capital_loss_carryover(schedule_d_result=loss_case(), line23_before_floor="1000",
                                   exemption="100")
        # 4 = 1,000 + 3,000 + 100 = 4,100; 5 = 3,000; 9 = 4,000 - 3,000; 14 = 1,500.
        self.assertEqual((w["4"], w["5"], w["9"], w["12"], w["14"]),
                         (D("4100.00"), D("3000.00"), D("1000.00"), D("0.00"), D("1500.00")))

    def test_line23_loss_increases_carryover(self):
        w = capital_loss_carryover(schedule_d_result=loss_case(), line23_before_floor="-2500",
                                   exemption="100")
        # 4 = -2,500 + 3,000 + 100 = 600; 9 = 4,000 - 600 = 3,400; 14 = 1,500.
        self.assertEqual((w["5"], w["9"], w["14"]), (D("600.00"), D("3400.00"), D("1500.00")))

    def test_long_term_loss_absorbs_excess_of_line_5(self):
        sd = schedule_d(short_amounts={"5": "-1000"}, long_amounts={"12": "-6000"})
        w = capital_loss_carryover(schedule_d_result=sd, line23_before_floor="5000",
                                   exemption="100")
        # 5 = 3,000; 9 = max(1,000 - 3,000, 0) = 0; 12 = 3,000 - 1,000 = 2,000; 14 = 4,000.
        self.assertEqual((w["9"], w["12"], w["14"]), (D("0.00"), D("2000.00"), D("4000.00")))

    def test_no_loss_no_worksheet(self):
        w = capital_loss_carryover(schedule_d_result=gain_case(), line23_before_floor="1",
                                   exemption="100")
        self.assertEqual((w["9"], w["14"]), (D("0.00"), D("0.00")))


class PartFive(unittest.TestCase):
    def test_zero_and_fifteen_percent_bands(self):
        v = part_v(taxable_income="15000", sd_18a_col2="14500", sd_19_col2="12500",
                   qualified_dividends="1000")
        # 22 12,500; 26 13,500; 27 1,500; 30 1,750; 36 11,750; 37 1,762.50; 42 150;
        # 43 1,912.50; 44 2,307 + 35% x 3,550 = 3,549.50.
        self.assertEqual((v["26"], v["27"], v["30"], v["36"], v["37"], v["42"], v["43"],
                          v["44"], v["45"]),
                         (D("13500.00"), D("1500.00"), D("1750.00"), D("11750.00"),
                          D("1762.5000"), D("150.00"), D("1912.5000"), D("3549.50"),
                          D("1912.50")))

    def test_twenty_percent_band(self):
        v = part_v(taxable_income="40000", sd_18a_col2="30000", sd_19_col2="30000",
                   qualified_dividends="0")
        # 27 10,000; 36 5,900 at 15% = 885; 40 24,100 at 20% = 4,820; 42 = 315 + 24% x 6,850
        # = 1,959; 43 7,664; 44 = 3,777 + 37% x 24,350 = 12,786.50.
        self.assertEqual((v["37"], v["41"], v["42"], v["44"], v["45"]),
                         (D("885.0000"), D("4820.0000"), D("1959.00"), D("12786.50"),
                          D("7664.00")))

    def test_gains_above_taxable_income(self):
        v = part_v(taxable_income="5000", sd_18a_col2="9000", sd_19_col2="9000",
                   qualified_dividends="0")
        # Line 32 subtracts line 30 from line 26 (9,000 - 3,250); 36 = 1,750 at 15%.
        self.assertEqual((v["30"], v["32"], v["36"], v["45"]),
                         (D("3250.00"), D("5750.00"), D("1750.00"), D("262.50")))

    def test_part_v_agrees_with_schedule_d_tax_worksheet(self):
        for ti, s18a, s19, qd in (("15000", "14500", "12500", "1000"),
                                  ("40000", "30000", "30000", "0"),
                                  ("2500", "800", "800", "300"),
                                  ("9000", "9000", "6000", "2500"),
                                  ("5000", "9000", "9000", "0")):
            with self.subTest(ti=ti):
                v = part_v(taxable_income=ti, sd_18a_col2=s18a, sd_19_col2=s19,
                           qualified_dividends=qd)
                w = schedule_d_tax_worksheet(taxable_income=ti, qualified_dividends=qd,
                                             sd_18a_col2=s18a, sd_18b_col2="0",
                                             sd_18c_col2="0", sd_19_col2=s19)
                self.assertEqual(v["45"], w.quantize(D("0.01")))


class LineOneA(unittest.TestCase):
    def test_method_choice(self):
        sd = gain_case()
        self.assertEqual(tax_line_1a(taxable_income="15000", schedule_d_result=sd,
                                     qualified_dividends_estate="1000")["1a"], D("1912.50"))
        self.assertEqual(tax_line_1a(taxable_income="15000", schedule_d_result=loss_case(),
                                     qualified_dividends_estate="0")["method"],
                         "tax rate schedule")
        r = tax_line_1a(taxable_income="15000", schedule_d_result=gain_case(
            unrecaptured_1250={"2": "1000"}), qualified_dividends_estate="0")
        self.assertEqual(r["method"], "Schedule D Tax Worksheet")
        self.assertEqual(tax_line_1a(taxable_income="0", schedule_d_result=sd,
                                     qualified_dividends_estate="0")["1a"], D("0.00"))

    def test_loss_with_qualified_dividends_uses_part_v(self):
        r = tax_line_1a(taxable_income="5000", schedule_d_result=loss_case(),
                        qualified_dividends_estate="2000")
        # 22 = 0; 26 2,000; 27 3,000; 30 = 3,250 - 3,000 = 250; 36 = 1,750; 37 262.50;
        # 42 = 300; 43 562.50; 44 = 315 + 24% x 1,850 = 759.
        self.assertEqual((r["method"], r["1a"]), ("Schedule D Part V", D("562.50")))

    def test_worksheet_exception_refused(self):
        with self.assertRaisesRegex(ValueError, "exception"):
            tax_line_1a(taxable_income="5000", schedule_d_result=schedule_d(
                short_amounts={"5": "-100"}, rate_28_gain={"2": "10"}),
                qualified_dividends_estate="100")


class PageOne(unittest.TestCase):
    def sd(self):
        return schedule_d(long_rows={"8a": {"d": "20000", "e": "8000"}})

    def test_capital_gain_trust_through_line_24(self):
        p = compute_page1(**{**PAGE1_BASE, "interest": "3000.00", "capital_gain": "12000.00"},
                          schedule_d=self.sd())
        # Line 17 15,000 - 100 = 14,900. Part V: 27 2,900; 30 350; 36 11,650 at 15% = 1,747.50;
        # 42 = 290; 45 = 2,037.50 (rate schedule alone would be 3,514.50).
        self.assertEqual((p["23"], p["24"], p["schedule_g_1a_method"]),
                         (D("14900.00"), D("2037.50"), "Schedule D Part V"))

    def test_loss_line4_and_carryover(self):
        p = compute_page1(**{**PAGE1_BASE, "interest": "2000.00", "capital_gain": "-3000.00"},
                          schedule_d=loss_case())
        # Line 17 -1,000; line 23 0 (loss); worksheet 4 = -1,100 + 3,000 + 100 = 2,000;
        # 9 = 4,000 - 2,000 = 2,000; 14 = 1,500.
        self.assertEqual((p["23"], p["24"]), (D("0.00"), D("0.00")))
        w = p["capital_loss_carryover"]
        self.assertEqual((w["5"], w["9"], w["14"]), (D("2000.00"), D("2000.00"), D("1500.00")))

    def test_line4_must_match_schedule_d(self):
        with self.assertRaisesRegex(ValueError, "line 4 must equal"):
            compute_page1(**{**PAGE1_BASE, "capital_gain": "11999.00"}, schedule_d=self.sd())
        with self.assertRaisesRegex(ValueError, "Capital gain present"):
            compute_page1(**{**PAGE1_BASE, "capital_gain": "12000.00"})


if __name__ == "__main__":
    unittest.main()


class Section691cCapitalGain(unittest.TestCase):
    def test_reduces_line_22(self):
        # i1041sd 2025 Part V Line 26: 2,500 of the section 691(c) deduction belongs to the
        # capital gain, so line 22 drops from 12,500 to 10,000: line 27 4,000 taxed 519
        # (315 + 24% x 850), 11,000 at 15% = 1,650; tax 2,169 instead of 1,912.50.
        r = tax_line_1a(taxable_income="15000", schedule_d_result=gain_case(),
                        qualified_dividends_estate="1000", section_691c_capital_gain="2500")
        self.assertEqual((r["part_v"]["22"], r["part_v"]["42"], r["1a"]),
                         (D("10000.00"), D("519.00"), D("2169.00")))
        with self.assertRaisesRegex(ValueError, "line 22"):
            tax_line_1a(taxable_income="15000", schedule_d_result=gain_case(),
                        qualified_dividends_estate="1000", section_691c_capital_gain="12500.01")
