"""Form 709 Schedules B and C (taxora/form709_schedules_b_c.py). Synthetic values, hand-checked.
Source: f709--2025.pdf Schedules B and C; i709--2025.pdf."""
import unittest
from decimal import Decimal as D

from taxora.form709_schedules_b_c import schedule_b, schedule_c
from taxora.form709_tax import gift_tax


class ScheduleBTests(unittest.TestCase):
    def test_hand_case(self):
        # (d) totals 30,000 + 12,000 = 42,000 -> line 2 = 12,000; (e) = 100,000 + 50,000.
        # line 3 = 150,000 + 12,000 = 162,000.
        r = schedule_b(periods=[{"credit": "0", "exemption": "30000.00", "taxable": "100000.00"},
                                {"credit": "9000.00", "exemption": "12000.00",
                                 "taxable": "50000.00"}], reviewed=True)
        self.assertEqual((r["2"], r["3"]), (D("12000.00"), D("162000.00")))

    def test_no_prior_periods_and_floor(self):
        r = schedule_b(periods=[], reviewed=True)
        self.assertEqual((r["2"], r["3"]), (D("0.00"), D("0.00")))
        r = schedule_b(periods=[{"credit": "0", "exemption": "30000.00", "taxable": "0"}],
                       reviewed=True)
        self.assertEqual(r["2"], D("0.00"))

    def test_refusals(self):
        with self.assertRaises(ValueError):
            schedule_b(periods=[{"credit": None, "exemption": "0", "taxable": "0"}], reviewed=True)
        with self.assertRaises(ValueError):
            schedule_b(periods=[{"credit": "0", "exemption": "-1.00", "taxable": "0"}],
                       reviewed=True)
        with self.assertRaises(ValueError):
            schedule_b(periods=[], reviewed=False)


class ScheduleCTests(unittest.TestCase):
    def test_hand_case_and_part_ii_line_7(self):
        # 1 = 13,990,000; DSUE applied 1,000,000; restored 0 -> 4 = 14,990,000;
        # tentative tax = 345,800 + 40% x 13,990,000 = 5,941,800.
        r = schedule_c(line1="13990000.00",
                       dsue_spouses=[{"portability": True, "received": "2000000.00",
                                      "applied": "1000000.00"}],
                       restored_exclusion="0", reviewed=True)
        self.assertEqual((r["2"], r["4"], r["5"]),
                         (D("1000000.00"), D("14990000.00"), D("5941800.00")))
        t = gift_tax(sched_a_line11_current_taxable="14000000.00",
                     line7_applicable_credit=str(r["part2_line_7"]))
        # tax on 14,000,000 = 345,800 + 40% x 13,000,000 = 5,545,800 < credit 5,941,800 -> 0 due.
        self.assertEqual(t["19"], D("0.00"))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "13,990,000"):
            schedule_c(line1="13990000.01", dsue_spouses=[], restored_exclusion="0",
                       reviewed=True)
        with self.assertRaisesRegex(ValueError, "column \\(e\\)"):
            schedule_c(line1="1", dsue_spouses=[{"portability": True, "received": "100.00",
                                                 "applied": "100.01"}],
                       restored_exclusion="0", reviewed=True)
        with self.assertRaisesRegex(ValueError, "portability"):
            schedule_c(line1="1", dsue_spouses=[{"portability": False, "received": "100.00",
                                                 "applied": "0"}],
                       restored_exclusion="0", reviewed=True)
        with self.assertRaises(ValueError):
            schedule_c(line1="1", dsue_spouses=[], restored_exclusion=None, reviewed=True)
        with self.assertRaises(ValueError):
            schedule_c(line1="1", dsue_spouses=[], restored_exclusion="0", reviewed=False)


if __name__ == "__main__":
    unittest.main()
