"""Item 31 draft: Schedule 8812 Credit Limit Worksheet B hand traces.
Source: references/federal/irs/2025/i1040s8--2025.pdf, Credit Limit Worksheet B lines 1-15."""
import unittest
from taxora.credit_limit_b_2025 import credit_limit_b, CreditLimitBError


class CreditLimitB(unittest.TestCase):
    def test_below_5100_branch(self):
        # children 2 -> line 2 = 3,400 (below 5,100, lines 7-10 blank). Earned 10,000 -> line 4 = 7,500,
        # line 5 = 1,125. Line 12 = 1,125; line 13 = min(3,400, 1,125) = 1,125; line 14 = 3,000 - 1,125 = 1,875.
        r = credit_limit_b(line1_sch8812_line12="3000.00", children_under17=2, earned_income="10000.00",
                           line15_sch3_credits="500.00")
        self.assertEqual((r["line2"], r["line5"], r["line12"], r["line13"], r["line14"]),
                         ("3400.00", "1125.00", "1125.00", "1125.00", "1875.00"))
        self.assertEqual(r["line15"], "500.00")

    def test_seven_to_ten_branch(self):
        # children 3 -> line 2 = 5,100. Line 5 = 1,125 < line 1 = 3,000, so go to lines 7-10.
        # line 9 = 2,000 + 0; line 10 = 500; line 11 = 1,500; line 12 = max(1,125, 1,500) = 1,500;
        # line 13 = min(5,100, 1,500) = 1,500; line 14 = 3,000 - 1,500 = 1,500.
        r = credit_limit_b(line1_sch8812_line12="3000.00", children_under17=3, earned_income="10000.00",
                           line7_withholding="2000.00", line8_schedule_amounts="0.00",
                           line10_form1040_plus_sch3="500.00")
        self.assertEqual((r["line11"], r["line12"], r["line14"]), ("1500.00", "1500.00", "1500.00"))

    def test_line5_at_or_above_line1_skips_to_line12(self):
        # Earned 30,000 -> line 4 = 27,500 -> line 5 = 4,125 >= line 1 = 3,000: lines 7-10 skipped, line 11 = 0.
        # line 13 = min(5,100, 4,125) = 4,125 > 3,000, so line 14 = 0.
        r = credit_limit_b(line1_sch8812_line12="3000.00", children_under17=3, earned_income="30000.00")
        self.assertEqual((r["line11"], r["line13"], r["line14"]), ("0.00", "4125.00", "0.00"))

    def test_negative_input_refused(self):
        with self.assertRaises(CreditLimitBError):
            credit_limit_b(line1_sch8812_line12="-1.00", children_under17=1, earned_income="0.00")


if __name__ == "__main__":
    unittest.main()
