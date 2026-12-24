"""Form 1041 (2025) ESBT Tax Worksheet, Schedule G line 4 (taxora/form1041_esbt_s_portion.py).
Synthetic values, checked by hand.

Sources: i1041--2025.pdf "Electing Small Business Trusts (ESBTs)", "ESBT (S Portion Only)" (tax is
37% of S-portion taxable income, no exemption, no income distribution deduction) and the ESBT Tax
Worksheet lines 1-17; f1041--2025.pdf Schedule G Part I line 4.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_esbt_s_portion import (s_portion_schedule_i, s_portion_tax,
                                            s_portion_tax_with_schedule_i)
from taxora.form1041_schedule_g import schedule_g
from tests.test_form1041_schedule_g import PART1_ZERO, PART2_ZERO

ZERO_LINES = {"1": "100000.00", "2a": "0", "2b": "0", "3": "0", "4": "0", "6": "0", "7": "5000.00",
              "8": "0", "9": "0", "10": "0", "11": "0", "14b": "0", "15a": "0", "15b": "0",
              "15c": "0", "15d": "0", "16": "0"}


def entries(**changes):
    out = dict(ZERO_LINES)
    out.update(changes)
    return out


class EsbtSPortionTests(unittest.TestCase):
    def test_ordinary_income_at_37_percent(self):
        # Line 5 = 100,000; line 12 = 5,000 (admin); line 13 = 95,000; 37% = 35,150.
        r = s_portion_tax(entries=entries(), reviewed=True)
        self.assertEqual(r["5"], D("100000.00"))
        self.assertEqual(r["13"], D("95000.00"))
        self.assertEqual(r["14a"], D("35150.00"))
        self.assertEqual(r["17"], D("35150.00"))

    def test_credit_and_recapture_flow_to_line_17(self):
        # 35,150 - 1,000 credit + 200 recapture = 34,350.
        r = s_portion_tax(entries=entries(**{"15a": "1000.00", "16": "200.00"}), reviewed=True)
        self.assertEqual(r["15e"], D("1000.00"))
        self.assertEqual(r["17"], D("34350.00"))

    def test_negative_other_income_reduces_line_5(self):
        # Line 5 = 100,000 - 20,000 = 80,000; 37% = 29,600.
        r = s_portion_tax(entries=entries(**{"4": "-20000.00", "7": "0"}), reviewed=True)
        self.assertEqual(r["5"], D("80000.00"))
        self.assertEqual(r["17"], D("29600.00"))

    def test_loss_gives_zero_tax(self):
        # Line 13 = 1,000 - 3,000 = -2,000; no tax, and nothing is carried to the non-S portion.
        r = s_portion_tax(entries=entries(**{"1": "1000.00", "7": "3000.00"}), reviewed=True)
        self.assertEqual(r["13"], D("-2000.00"))
        self.assertEqual(r["17"], D("0.00"))

    def test_refuses_unreviewed(self):
        with self.assertRaises(ValueError):
            s_portion_tax(entries=entries(), reviewed=False)

    def test_refuses_missing_required_line(self):
        e = entries()
        del e["14b"]
        with self.assertRaisesRegex(ValueError, "14b"):
            s_portion_tax(entries=e, reviewed=True)

    def test_qualified_dividends_max_tax_above_20_percent_band(self):
        # Line 1 = 100,000; 2a = 4,000 (all qualified); 7 = 5,000. Line 5 = 104,000; line 13 = 99,000.
        # QD worksheet: 3,250 at 0% is used up by ordinary (95,000); 4,000 at 20% = 800;
        # ordinary 95,000 at 37% = 35,150; total 35,950 (plain 37% would be 36,630).
        r = s_portion_tax(entries=entries(**{"1": "100000.00", "2a": "4000.00", "2b": "4000.00",
                                             "7": "5000.00"}), reviewed=True)
        self.assertEqual(r["13"], D("99000.00"))
        self.assertEqual(r["14a"], D("35950.00"))

    def test_qualified_dividends_in_zero_percent_band(self):
        # Line 13 = 3,000 (ordinary 2,000 + qualified 1,000). 0% band of 3,250 covers the 1,000
        # of qualified dividends; ordinary 2,000 at 37% = 740 (plain 37% would be 1,110).
        r = s_portion_tax(entries=entries(**{"1": "2000.00", "2a": "1000.00", "2b": "1000.00",
                                             "7": "0"}), reviewed=True)
        self.assertEqual(r["13"], D("3000.00"))
        self.assertEqual(r["14a"], D("740.00"))

    def test_qualified_dividends_split_15_and_20_percent(self):
        # Line 13 = 20,000; qualified 10,000; ordinary 10,000 fills the 0% band.
        # 15%: 5,900 (up to 15,900 on line 11) = 885; 20%: 4,100 = 820; ordinary 10,000 at 37% = 3,700.
        r = s_portion_tax(entries=entries(**{"1": "10000.00", "2a": "10000.00", "2b": "10000.00",
                                             "7": "0"}), reviewed=True)
        self.assertEqual(r["13"], D("20000.00"))
        self.assertEqual(r["14a"], D("5405.00"))

    def test_qualified_dividends_with_loss_gives_zero_tax(self):
        # Line 13 = 1,000 + 1,000 - 5,000 = -3,000; no tax on qualified dividends either.
        r = s_portion_tax(entries=entries(**{"1": "1000.00", "2a": "1000.00", "2b": "1000.00",
                                             "7": "5000.00"}), reviewed=True)
        self.assertEqual(r["13"], D("-3000.00"))
        self.assertEqual(r["14a"], D("0.00"))

    def test_refuses_capital_gain(self):
        with self.assertRaisesRegex(ValueError, "capital gain"):
            s_portion_tax(entries=entries(**{"3": "100.00"}), reviewed=True)

    def test_refuses_qualified_dividends_above_ordinary_dividends(self):
        with self.assertRaisesRegex(ValueError, "2b"):
            s_portion_tax(entries=entries(**{"2a": "100.00", "2b": "200.00"}), reviewed=True)

    def test_refuses_negative_deduction(self):
        with self.assertRaises(ValueError):
            s_portion_tax(entries=entries(**{"7": "-1.00"}), reviewed=True)

    def test_refuses_credits_larger_than_tax(self):
        with self.assertRaisesRegex(ValueError, "15e"):
            s_portion_tax(entries=entries(**{"15a": "40000.00"}), reviewed=True)

    def test_refuses_unknown_line(self):
        with self.assertRaises(ValueError):
            s_portion_tax(entries={**entries(), "99": "1.00"}, reviewed=True)


class ScheduleGLine4Tests(unittest.TestCase):
    def test_line_4_takes_worksheet_line_17_and_flows_to_line_9(self):
        g = schedule_g(part1=dict(PART1_ZERO), part2=dict(PART2_ZERO),
                       esbt_s_portion={"entries": entries(), "reviewed": True})
        self.assertEqual(g["4"], D("35150.00"))
        self.assertEqual(g["9"], D("35150.00"))
        self.assertEqual(g["esbt_s_portion"]["17"], D("35150.00"))

    def test_line_4_refused_without_worksheet(self):
        p1 = dict(PART1_ZERO)
        p1["4"] = "1000.00"
        with self.assertRaisesRegex(ValueError, "esbt_s_portion"):
            schedule_g(part1=p1, part2=dict(PART2_ZERO))

    def test_worksheet_and_entered_line_4_together_refused(self):
        p1 = dict(PART1_ZERO)
        p1["4"] = "1.00"
        with self.assertRaisesRegex(ValueError, "not both"):
            schedule_g(part1=p1, part2=dict(PART2_ZERO),
                       esbt_s_portion={"entries": entries(), "reviewed": True})


class SPortionScheduleITests(unittest.TestCase):
    """S-portion Schedule I (i1041si 2025 "ESBTs"): line 54 feeds ESBT Tax Worksheet line 14b."""

    def no_14b(self, **changes):
        e = entries(**changes)
        del e["14b"]
        return e

    def test_no_amt_when_regular_s_portion_tax_is_higher(self):
        # Line 13 = 95,000; 14a = 35,150. Schedule I line 27 = 95,000 -> line 49 = 95,000 - 30,700
        # = 64,300 -> line 50 = 26% = 16,718; 16,718 - 35,150 < 0, so line 54 = 0.
        r = s_portion_tax_with_schedule_i(entries=self.no_14b(), reviewed=True,
                                          schedule_i={"adjustments": {}, "reviewed": True})
        self.assertEqual(r["schedule_i"]["49"], D("64300.00"))
        self.assertEqual(r["schedule_i"]["50"], D("16718.00"))
        self.assertEqual(r["14b"], D("0.00"))
        self.assertEqual(r["17"], D("35150.00"))

    def test_amt_from_depreciation_adjustment(self):
        # Line 13 = 10,000 (no deductions); 14a = 3,700. Schedule I line 12 = 100,000 (AMT
        # depreciation add-back) -> line 23 = line 27 = 110,000. Line 44 = 110,000, line 46 =
        # 7,500, line 47 = 1,875, line 48 = 28,825, line 49 = 81,175, line 50 = 26% = 21,105.50.
        # Line 54 = 21,105.50 - 3,700 = 17,405.50; line 17 = 3,700 + 17,405.50 = 21,105.50.
        r = s_portion_tax_with_schedule_i(
            entries=self.no_14b(**{"1": "10000.00", "7": "0"}), reviewed=True,
            schedule_i={"adjustments": {"12": "100000.00"}, "reviewed": True})
        s = r["schedule_i"]
        self.assertEqual((s["27"], s["46"], s["47"], s["48"], s["49"]),
                         (D("110000.00"), D("7500.00"), D("1875.00"), D("28825.00"),
                          D("81175.00")))
        self.assertEqual(s["50"], D("21105.50"))
        self.assertEqual(r["14b"], D("17405.50"))
        self.assertEqual(r["17"], D("21105.50"))

    def test_s_portion_credit_reduces_schedule_i_line_53_not_line_50(self):
        # Same as above with a 1,000 foreign tax credit (line 15a): line 53 = 3,700 - 1,000
        # = 2,700; line 54 = 21,105.50 - 2,700 = 18,405.50. Line 17 = 3,700 + 18,405.50 - 1,000.
        r = s_portion_tax_with_schedule_i(
            entries=self.no_14b(**{"1": "10000.00", "7": "0", "15a": "1000.00"}), reviewed=True,
            schedule_i={"adjustments": {"12": "100000.00"}, "reviewed": True})
        self.assertEqual(r["schedule_i"]["53"], D("2700.00"))
        self.assertEqual(r["schedule_i"]["54"], D("18405.50"))
        self.assertEqual(r["17"], D("21105.50"))

    def test_loss_gives_no_amt(self):
        # Line 13 = -2,000 -> line 27 is at or below 30,700, so line 54 = 0 (Schedule I stop rule).
        r = s_portion_tax_with_schedule_i(
            entries=self.no_14b(**{"1": "1000.00", "7": "3000.00"}), reviewed=True,
            schedule_i={"adjustments": {}, "reviewed": True})
        self.assertEqual(r["schedule_i"]["54"], D("0.00"))
        self.assertEqual(r["17"], D("0.00"))

    def test_schedule_g_line_4_uses_schedule_i_amt(self):
        g = schedule_g(part1=dict(PART1_ZERO), part2=dict(PART2_ZERO),
                       esbt_s_portion={"entries": self.no_14b(**{"1": "10000.00", "7": "0"}),
                                       "reviewed": True,
                                       "schedule_i": {"adjustments": {"12": "100000.00"},
                                                      "reviewed": True}})
        self.assertEqual(g["4"], D("21105.50"))

    def test_refuses_14b_entered_with_schedule_i(self):
        with self.assertRaisesRegex(ValueError, "14b"):
            s_portion_tax_with_schedule_i(entries=entries(), reviewed=True,
                                          schedule_i={"adjustments": {}, "reviewed": True})

    def test_refuses_unreviewed(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            s_portion_tax_with_schedule_i(entries=self.no_14b(), reviewed=False,
                                          schedule_i={"adjustments": {}, "reviewed": True})

    def test_refuses_qualified_dividends(self):
        with self.assertRaisesRegex(ValueError, "Part IV"):
            s_portion_tax_with_schedule_i(
                entries=self.no_14b(**{"1": "10000.00", "2a": "1000.00", "2b": "1000.00",
                                       "7": "0"}),
                reviewed=True, schedule_i={"adjustments": {}, "reviewed": True})

    def test_refuses_refused_schedule_i_lines(self):
        for line in ("6", "22", "24", "1", "28"):
            with self.subTest(line=line), self.assertRaises(ValueError):
                s_portion_schedule_i(line13="1000", line14a="370", adjustments={line: "1.00"},
                                     reviewed=True)

    def test_refuses_estate_tax_deduction_on_s_portion(self):
        from taxora.form1041_schedule_i import part_i, schedule_i
        with self.assertRaisesRegex(ValueError, "estate tax deduction"):
            schedule_i(part_i_result=part_i(line1="110000"), estate_tax_deduction="1.00",
                       schedule_g_1a="3700", esbt=True)


if __name__ == "__main__":
    unittest.main()
