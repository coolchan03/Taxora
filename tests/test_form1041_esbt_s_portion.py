"""Form 1041 (2025) ESBT Tax Worksheet, Schedule G line 4 (taxora/form1041_esbt_s_portion.py).
Synthetic values, checked by hand.

Sources: i1041--2025.pdf "Electing Small Business Trusts (ESBTs)", "ESBT (S Portion Only)" (tax is
37% of S-portion taxable income, no exemption, no income distribution deduction) and the ESBT Tax
Worksheet lines 1-17; f1041--2025.pdf Schedule G Part I line 4.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_esbt_s_portion import s_portion_tax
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


if __name__ == "__main__":
    unittest.main()
