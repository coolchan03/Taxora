"""Form 706 Schedules J, K, L and O line totals. Synthetic amounts only.

Source: references/federal/irs/2025/f706sj--2025.pdf, f706sk--2025.pdf, f706sl--2025.pdf,
f706so--2025.pdf (Rev. 8-2025): the line structure and the Part V item each total feeds.
"""
import unittest
from decimal import Decimal

from taxora.form706_schedules import schedule_j, schedule_k, schedule_l, schedule_o


class ScheduleTests(unittest.TestCase):
    def test_schedule_j_line12_feeds_part_v_item14(self):
        out = schedule_j(funeral_items=["1000", "500"], admin_items=["3000", "200"],
                         misc_items=["100"], w_funeral="50", w_misc="0")
        self.assertEqual(out["5"], Decimal("1550.00"))
        self.assertEqual(out["11"], Decimal("3300.00"))
        self.assertEqual(out["12"], Decimal("4850.00"))

    def test_schedule_k_line6_and_line10(self):
        out = schedule_k(debt_items=["10000", "2500"], mortgage_items=["40000"], w_debts="1000")
        self.assertEqual(out["6"], Decimal("13500.00"))
        self.assertEqual(out["10"], Decimal("40000.00"))

    def test_schedule_l_line4_and_line8(self):
        out = schedule_l(loss_items=["700"], admin_not_claims_items=["300"], w_admin="25")
        self.assertEqual(out["4"], Decimal("700.00"))
        self.assertEqual(out["8"], Decimal("325.00"))

    def test_schedule_o_line8_is_net_of_estate_taxes(self):
        out = schedule_o(gift_items=["100000"], w_gifts="0", line7a="5000", line7b="0", line7c="0")
        self.assertEqual(out["6"], Decimal("100000.00"))
        self.assertEqual(out["7d"], Decimal("5000.00"))
        self.assertEqual(out["8"], Decimal("95000.00"))

    def test_blank_item_refused(self):
        with self.assertRaises(ValueError):
            schedule_k(debt_items=[None], mortgage_items=[])


if __name__ == "__main__":
    unittest.main()
