"""Schedule I (Form 1041) 2025 AMT for estates and trusts (taxora/form1041_schedule_i.py).
Synthetic values, checked by hand.

Sources: f1041si--2025.pdf Parts I-IV ($30,700 exemption, $102,500 phase-out, $225,300,
$239,100 / $4,782, $3,250, $15,900); i1041si--2025.pdf lines 1, 22, 28, 29, 39, 56-58.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_schedule_d import part_v
from taxora.form1041_schedule_i import (part_i, part_ii, part_iv, part_iv_inputs_from_part_v,
                                        schedule_i)


def no_distribution_part_ii(p1):
    return part_ii(part_i_result=p1, page1_line4="0")


class PartOne(unittest.TestCase):
    def test_adjustments_and_199a(self):
        p1 = part_i(line1="150000", adjustments={"3": "10000", "4": "500", "9": "200000",
                                                 "12": "-1500"},
                    section199a_deduction="2000")
        # 150,000 + 10,000 - 500 + 200,000 - 1,500 - 2,000 = 356,000.
        self.assertEqual((p1["21"], p1["23"]), (D("-2000.00"), D("356000.00")))

    def test_atnold_limited_to_90_percent(self):
        p1 = part_i(line1="40000", adjustments={"3": "10000"}, atnol_carryover="100000")
        self.assertEqual((p1["22"], p1["23"]), (D("45000.00"), D("5000.00")))
        p1 = part_i(line1="40000", atnol_carryover="20000")
        self.assertEqual(p1["22"], D("20000.00"))

    def test_nol_deduction_added_back(self):
        self.assertEqual(part_i(line1="10000", nol_deduction="4000")["23"], D("14000.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "line 6"):
            part_i(line1="1", adjustments={"6": "1"})
        with self.assertRaisesRegex(ValueError, "negative"):
            part_i(line1="1", adjustments={"4": "-1"})
        with self.assertRaisesRegex(ValueError, "Unknown"):
            part_i(line1="1", adjustments={"23": "1"})


class PartTwo(unittest.TestCase):
    def test_distribution_deduction_on_minimum_tax_basis(self):
        p1 = part_i(line1="80000", adjustments={"3": "5000", "7": "20000"})
        p2 = part_ii(part_i_result=p1, page1_line4="0", required_current="40000")
        # 28 = 105,000 = 35; 38 = 40,000; 39 = 0; 42 = smaller of 40,000 or 105,000.
        self.assertEqual((p2["28"], p2["35"], p2["42"]),
                         (D("105000.00"), D("105000.00"), D("40000.00")))

    def test_tax_exempt_interest_fraction(self):
        p1 = part_i(line1="30000")
        p2 = part_ii(part_i_result=p1, page1_line4="0", tax_exempt_interest_29="10000",
                     required_current="20000")
        # 35 = 40,000 > 38 = 20,000: 39 = 10,000 x 20,000 / 40,000 = 5,000; 40 = 15,000;
        # 41 = 30,000; 42 = 15,000.
        self.assertEqual((p2["39"], p2["40"], p2["41"], p2["42"]),
                         (D("5000.00"), D("15000.00"), D("30000.00"), D("15000.00")))

    def test_line_28_loss_rules(self):
        p1 = part_i(line1="-5000")
        self.assertEqual(part_ii(part_i_result=p1, page1_line4="-3000")["28"], D("-3000.00"))
        self.assertEqual(part_ii(part_i_result=p1, page1_line4="-8000")["28"], D("-5000.00"))
        self.assertEqual(part_ii(part_i_result=p1, page1_line4="1000")["28"], D("0.00"))
        # 199A deduction is added back before the test: -1,000 - 2,000 + 2,000.
        p1 = part_i(line1="-1000", section199a_deduction="2000")
        self.assertEqual(part_ii(part_i_result=p1, page1_line4="0")["28"], D("0.00"))
        p1 = part_i(line1="5000", section199a_deduction="2000")
        self.assertEqual(part_ii(part_i_result=p1, page1_line4="0")["28"], D("5000.00"))

    def test_capital_gain_lines(self):
        p1 = part_i(line1="50000")
        p2 = part_ii(part_i_result=p1, page1_line4="20000", schedule_d_19_col1="8000",
                     line33="20000")
        # 35 = 50,000 + 8,000 - 20,000 = 38,000.
        self.assertEqual(p2["35"], D("38000.00"))


class PartThree(unittest.TestCase):
    def test_full_phase_out_and_28_percent(self):
        p1 = part_i(line1="150000", adjustments={"3": "10000", "9": "200000"})
        r = schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1),
                       schedule_g_1a="53449.50")
        # 27 = 360,000 >= 225,300: 49 = 360,000; 50 = 100,800 - 4,782 = 96,018;
        # 54 = 96,018 - 53,449.50.
        self.assertEqual((r["49"], r["50"], r["54"]),
                         (D("360000.00"), D("96018.00"), D("42568.50")))

    def test_partial_phase_out_and_26_percent(self):
        p1 = part_i(line1="150000", adjustments={"3": "10000"})
        r = schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1),
                       schedule_g_1a="30000", schedule_g_2a="500")
        # 46 = 57,500; 47 = 14,375; 48 = 16,325; 49 = 143,675; 50 = 37,355.50;
        # 53 = 29,500; 54 = 7,855.50.
        self.assertEqual((r["46"], r["48"], r["49"], r["50"], r["53"], r["54"]),
                         (D("57500.00"), D("16325.0000"), D("143675.0000"), D("37355.50"),
                          D("29500.00"), D("7855.50")))

    def test_distribution_and_estate_tax_deduction_reduce_line_27(self):
        p1 = part_i(line1="80000", adjustments={"3": "5000", "7": "20000"})
        p2 = part_ii(part_i_result=p1, page1_line4="0", required_current="40000")
        r = schedule_i(part_i_result=p1, part_ii_result=p2, estate_tax_deduction="1000",
                       schedule_g_1a="5000")
        # 27 = 105,000 - 41,000 = 64,000; 48 = 30,700; 49 = 33,300; 50 = 8,658; 54 = 3,658.
        self.assertEqual((r["27"], r["49"], r["50"], r["54"]),
                         (D("64000.00"), D("33300.00"), D("8658.00"), D("3658.00")))

    def test_at_or_below_30700_no_amt(self):
        p1 = part_i(line1="30700")
        r = schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1),
                       schedule_g_1a="0")
        self.assertEqual(r["54"], D("0.00"))
        self.assertNotIn("49", r)

    def test_esbt_s_portion_schedule_i(self):
        # S portion: no Part II. Line 27 = 110,000 -> line 49 = 110,000 - 28,825 = 81,175 (the
        # 25% phase-out of 7,500 is 1,875); line 50 = 26% = 21,105.50; line 53 = 3,700 (ESBT
        # line 14a); line 54 = 17,405.50.
        p1 = part_i(line1="110000")
        r = schedule_i(part_i_result=p1, schedule_g_1a="3700", esbt=True)
        self.assertEqual((r["24"], r["25"], r["27"], r["49"]),
                         (D("0.00"), D("0.00"), D("110000.00"), D("81175.00")))
        self.assertEqual((r["50"], r["53"], r["54"]),
                         (D("21105.50"), D("3700.00"), D("17405.50")))

    def test_esbt_refusals(self):
        p1 = part_i(line1="110000")
        with self.assertRaisesRegex(ValueError, "Part II"):
            schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1),
                       schedule_g_1a="0", esbt=True)
        with self.assertRaisesRegex(ValueError, "Part IV"):
            schedule_i(part_i_result=p1, schedule_g_1a="0", esbt=True,
                       capital_gain_rates=dict(line56="0", line57="0", line63="0", line70="0"))
        with self.assertRaisesRegex(ValueError, "estate tax deduction"):
            schedule_i(part_i_result=p1, estate_tax_deduction="1", schedule_g_1a="0", esbt=True)

    def test_non_esbt_requires_part_ii(self):
        with self.assertRaisesRegex(ValueError, "Part II"):
            schedule_i(part_i_result=part_i(line1="1"), schedule_g_1a="0")


class PartFour(unittest.TestCase):
    def test_twenty_percent_band(self):
        r = part_iv(line55="100000", line56="50000", line57="0", line63="70000",
                    line70="70000")
        # 60 = 50,000 at 26% = 13,000; 76 = 50,000 at 20% = 10,000; 81 = 23,000; 82 = 26,000.
        self.assertEqual((r["61"], r["74"], r["77"], r["81"], r["82"], r["83"]),
                         (D("13000.00"), D("0.00"), D("10000.00"), D("23000.00"),
                          D("26000.00"), D("23000.00")))

    def test_fifteen_percent_band(self):
        r = part_iv(line55="40000", line56="30000", line57="0", line63="5000", line70="5000")
        # 61 = 2,600; 72 = 10,900; 74 = 1,635; 76 = 19,100; 77 = 3,820; 83 = 8,055.
        self.assertEqual((r["61"], r["72"], r["74"], r["77"], r["83"]),
                         (D("2600.00"), D("10900.00"), D("1635.00"), D("3820.00"),
                          D("8055.00")))

    def test_unrecaptured_1250_gain_at_25_percent(self):
        r = part_iv(line55="40000", line56="25000", line57="5000", line63="5000",
                    line70="5000", sdtw_line10="30000")
        # 58 = min(30,000, 30,000); 60 = 10,000; 73 = 10,900; 76 = 14,100; 79 = 5,000;
        # 80 = 1,250; 81 = 2,600 + 1,635 + 2,820 + 1,250 = 8,305.
        self.assertEqual((r["58"], r["76"], r["79"], r["80"], r["83"]),
                         (D("30000.00"), D("14100.00"), D("5000.00"), D("1250.00"),
                          D("8305.00")))
        with self.assertRaisesRegex(ValueError, "line 10"):
            part_iv(line55="1", line56="0", line57="1", line63="0", line70="0")

    def test_zero_percent_band(self):
        r = part_iv(line55="50000", line56="10000", line57="0", line63="1000", line70="1000")
        # 64 = 2,250 taxed at 0%; 67 = 7,750; 72 = 15,900 - 3,250 = 12,650; 73 = 7,750;
        # 75 = 10,000; 76 = 0; 81 = 26% x 40,000 + 15% x 7,750 = 10,400 + 1,162.50.
        self.assertEqual((r["66"], r["73"], r["76"], r["83"]),
                         (D("2250.00"), D("7750.00"), D("0.00"), D("11562.5000")))

    def test_schedule_i_with_part_v_inputs(self):
        v = part_v(taxable_income="149900", sd_18a_col2="100000", sd_19_col2="100000",
                   qualified_dividends="0")
        p1 = part_i(line1="150000", adjustments={"9": "200000"})
        r = schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1),
                       schedule_g_1a=v["45"], capital_gain_rates=part_iv_inputs_from_part_v(v))
        # 55 = 350,000; 56 = 100,000; 60 = 250,000: 70,000 - 4,782 = 65,218;
        # 63/70 = 49,900 so no 0% or 15%; 76 = 100,000 at 20% = 20,000; 81 = 85,218;
        # 82 = 98,000 - 4,782 = 93,218; 50 = 85,218.
        self.assertEqual((r["part_iv"]["61"], r["part_iv"]["77"], r["50"]),
                         (D("65218.00"), D("20000.00"), D("85218.00")))
        # Regular tax: 49,900 at the rate schedule (3,777 + 37% x 34,250 = 16,449.50)
        # plus 100,000 at 20% = 36,449.50; AMT = 85,218 - 36,449.50.
        self.assertEqual((v["45"], r["54"]), (D("36449.50"), D("48768.50")))


if __name__ == "__main__":
    unittest.main()


class AmtForm1116(unittest.TestCase):
    """Line 51 from AMT Forms 1116 (i1041si 2025, Line 51, Steps 1-8)."""

    def test_no_part_iv_line18_is_line27(self):
        # Line 27 = 360,000, line 50 = 96,018 (above). AMT Form 1116 passive: line 15 = 36,000, line 18 = 360,000,
        # line 19 = 0.1000, line 21 = 9,601.80, line 24 = the 5,000 of tax paid -> line 51 = 5,000, line 54 = 96,018 -
        # 5,000 - 53,449.50 = 37,568.50.
        p1 = part_i(line1="150000", adjustments={"3": "10000", "9": "200000"})
        r = schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1), schedule_g_1a="53449.50",
                       amt_form1116={"categories": [{"category": "passive", "taxes_paid_line9": "5000",
                                                     "foreign_income_line15": "36000"}], "reviewed": True})
        self.assertEqual((r["amt_form1116"]["line18"], r["51"], r["54"]),
                         (D("360000.00"), D("5000.00"), D("37568.50")))
        with self.assertRaises(ValueError):
            schedule_i(part_i_result=p1, part_ii_result=no_distribution_part_ii(p1), schedule_g_1a="53449.50",
                       amt_foreign_tax_credit="1", amt_form1116={"categories": [], "reviewed": True})

    def test_amt_worksheet_for_line_18(self):
        # Line 27 = 210,000; Part IV: line 60 = 156,175 > 0, line 81 (50,605.50) < line 82 (53,605.50): worksheet line
        # 1 = 210,000, line 6 = line 76 (50,000) x 0.2857 = 14,285, line 12 = 195,715. Line 19 = 20,000 / 195,715 =
        # 0.1022; line 21 = 50,605.50 x 0.1022 = 5,171.88 (6,000 paid) -> line 51. With the adjustment exception
        # elected (line 60 under 239,100, foreign amounts under 20,000), line 18 = 210,000: 0.0952 -> 4,817.64.
        p1 = part_i(line1="200000", adjustments={"3": "10000"})
        args = dict(part_i_result=p1, part_ii_result=part_ii(part_i_result=p1, page1_line4="0"), schedule_g_1a="40000",
                    capital_gain_rates={"line56": "50000", "line57": "0", "line63": "50000", "line70": "50000"})
        amt = {"categories": [{"category": "passive", "taxes_paid_line9": "6000", "foreign_income_line15": "20000"}],
               "foreign_qd_and_net_capital_gain": "15000", "reviewed": True}
        r = schedule_i(**args, amt_form1116=amt)
        self.assertEqual((r["amt_form1116"]["line18"], r["51"]), (D("195715.00"), D("5171.88")))
        r2 = schedule_i(**args, amt_form1116=dict(amt, elect_adjustment_exception=True))
        self.assertEqual(r2["51"], D("4817.64"))

