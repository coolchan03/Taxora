"""Schedule F (2025) rough draft: hand arithmetic from the printed Parts I-III of f1040sf--2025.pdf."""
import unittest

from taxora.schedule_f_2025 import ScheduleFError, farm_income as f


class ScheduleFDraft(unittest.TestCase):
    def test_profit_line9_minus_expenses(self):
        # Part I: 1c 10,000 + 2 5,000 = 15,000 ; expenses 16 (feed) 3,000 + 25 (repairs) 2,000 = 5,000
        r = f(part1={"1c": "10000.00", "2": "5000.00"}, expenses={"16": "3000.00", "25": "2000.00"})
        self.assertEqual((r["9"], r["33"], r["34"], r["schedule1_line6"]), ("15000.00", "5000.00", "10000.00", "10000.00"))
        self.assertFalse(r["loss_flag"])

    def test_loss_flagged_negative_line34(self):
        r = f(part1={"2": "1000.00"}, expenses={"19": "3000.00"})
        self.assertEqual(r["34"], "-2000.00")
        self.assertTrue(r["loss_flag"])

    def test_livestock_cost_of_goods_flows_to_part1(self):
        # Part III: sales 37 = 8,000; line 47 = 45 (1,000) + 46 (2,000) = 3,000; line 48 = 500
        # line 49 = 2,500; line 50 = 8,000 - 2,500 = 5,500 -> line 9
        r = f(part3={"37": "8000.00"}, line45="1000.00", line46="2000.00", line48="500.00")
        self.assertEqual((r["49"], r["50"], r["9"]), ("2500.00", "5500.00", "5500.00"))

    def test_refusals(self):
        with self.assertRaises(ScheduleFError):
            f(part1={"99": "1.00"})
        with self.assertRaises(ScheduleFError):
            f(part1={"2": "-1.00"})
        with self.assertRaises(ScheduleFError):
            f(part3={"37": "100.00"}, line45="0", line46="0", line48="500.00")


if __name__ == "__main__":
    unittest.main()
