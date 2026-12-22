"""ESBT NIIT S-portion worksheet (taxora/form1041_esbt_niit_s_portion.py). Synthetic values,
checked by hand against i8960--2025.pdf "Special computational rules for ESBTs" and the
Schedule G line 5 route in taxora/form1041_schedule_g.py.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_esbt_niit_s_portion import esbt_niit, s_portion_worksheet
from taxora.form1041_schedule_g import schedule_g
from tests.test_form1041_schedule_g import part1, part2

S = dict(line8="30000", line11="4000", s_gross_income_agi="30000", s_agi_deductions="1000")
NON_S = dict(non_s_line8="80000", deductions_line11="5000", non_s_agi="60000",
             deductions_18b="10000")


class ESBTNIITSPortionTests(unittest.TestCase):
    def test_s_worksheet_hand_check(self):
        # S line 12 = 30,000 - 4,000 = 26,000 (line 7); S 19a item = 30,000 - 1,000 = 29,000.
        w = s_portion_worksheet(entries=S, reviewed=True)
        self.assertEqual((w["12"], w["7"], w["19a"]), (D("26000.00"), D("26000.00"), D("29000.00")))

    def test_combined_esbt_niit_hand_check(self):
        # i8960 2025 ESBT steps: line 8 = 80,000 + 26,000 = 106,000; line 11 (non-S) 5,000;
        # 12 = 101,000; 18c = 101,000 - 10,000 = 91,000; 19a = 60,000 + 29,000 = 89,000;
        # 19c = 89,000 - 15,650 = 73,350; line 20 = 73,350; 3.8% = 2,787.30.
        r = esbt_niit(**NON_S, s_portion_entries=S, reviewed=True)
        self.assertEqual((r["8"], r["12"], r["18c"], r["19a"], r["19c"], r["20"]),
                         (D("106000.00"), D("101000.00"), D("91000.00"), D("89000.00"),
                          D("73350.00"), D("73350.00")))
        self.assertEqual(r["21"], D("2787.30"))

    def test_s_portion_loss_feeds_line_7_negative(self):
        # S loss: line 12 = 2,000 - 5,000 = -3,000; 19a item = 4,000 - 9,000 = -5,000.
        w = s_portion_worksheet(entries=dict(line8="2000", line11="5000",
                                             s_gross_income_agi="4000", s_agi_deductions="9000"),
                                reviewed=True)
        self.assertEqual((w["7"], w["19a"]), (D("-3000.00"), D("-5000.00")))
        # Non-S AGI 20,000 + (-5,000) = 15,000, below 15,650: no NIIT.
        r = esbt_niit(non_s_line8="10000", deductions_line11="0", non_s_agi="20000",
                      deductions_18b="0", s_portion_entries=dict(
                          line8="2000", line11="5000", s_gross_income_agi="4000",
                          s_agi_deductions="9000"), reviewed=True)
        self.assertEqual((r["19a"], r["21"]), (D("15000.00"), D("0.00")))

    def test_refusals_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "reviewed"):
            s_portion_worksheet(entries=S, reviewed=False)
        with self.assertRaisesRegex(ValueError, "not built"):
            s_portion_worksheet(entries=dict(S, disposition_s_corp_stock="100"), reviewed=True)
        with self.assertRaisesRegex(ValueError, "grantor portion"):
            s_portion_worksheet(entries=dict(S, grantor_portion=True), reviewed=True)
        for key in ("line8", "line11", "s_agi_deductions"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                s_portion_worksheet(entries=dict(S, **{key: "-1"}), reviewed=True)
        with self.subTest("missing"), self.assertRaisesRegex(ValueError, "Missing"):
            s_portion_worksheet(entries={k: v for k, v in S.items() if k != "line8"},
                                reviewed=True)

    def test_schedule_g_line_5_route(self):
        p1 = part1()
        del p1["5"]
        g = schedule_g(part1=p1, part2=part2(), form8960_esbt=dict(
            NON_S, s_portion_entries=S, reviewed=True))
        self.assertEqual((g["5"], g["9"]), (D("2787.30"), D("2787.30")))
        self.assertIn("s_portion_worksheet", g["form8960"])


if __name__ == "__main__":
    unittest.main()
