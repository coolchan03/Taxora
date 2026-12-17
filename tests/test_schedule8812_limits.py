"""Schedule 8812 Credit Limit Worksheets A and B and the Earned Income Worksheet, 2025
(i1040s8--2025.pdf pages 3-7). Synthetic amounts, hand-checked line by line."""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.schedule8812_limits import (credit_limit_worksheet_a, credit_limit_worksheet_b,
                                         earned_income_worksheet)


class EarnedIncomeWorksheetTests(unittest.TestCase):
    def test_wages_less_business_loss_and_se_deduction(self):
        # 3 = 20,000 + 0 - 2,000 = 18,000; 5 = 706.50; 7 = 17,293.50.
        amt, l = earned_income_worksheet(form1040_line1z="20000", business_profit="-2000",
                                         schedule1_line15="706.50")
        self.assertEqual((l["3"], l["6"], l["7"], amt), ("18000.00", "706.50", "17293.50", 1729350))

    def test_farm_optional_method_caps_line_2e(self):
        # 2c profit 5,000, 2d (Schedule SE line 15) 4,000: 2e = 4,000; combat pay 1,000 on 1b.
        amt, l = earned_income_worksheet(form1040_line1z="0", nontaxable_combat_pay="1000",
                                         farm_profit="5000", farm_optional_line15="4000")
        self.assertEqual((l["2e"], l["7"]), ("4000.00", "5000.00"))

    def test_zero_or_less_stops(self):
        amt, l = earned_income_worksheet(form1040_line1z="1000", business_profit="-3000")
        self.assertEqual((amt, l["7"]), (0, "0.00"))


class CreditLimitWorksheetBTests(unittest.TestCase):
    def test_three_children_fifteen_percent_wins(self):
        # 1 = 6,600; 2 = 5,100; 4 = 17,500; 5 = 2,625; 9 = 1,530; 10 = 3,000 (EIC); 11 = 0;
        # 12 = 2,625; 13 = 2,625; 14 = 3,975; 15 = 1,000 (Schedule 3 line 5a).
        line15, w = credit_limit_worksheet_b(line12_8812="6600", ctc_children=3, earned_income="20000",
                                             ss_medicare_withheld="1530", form1040_27a="3000",
                                             schedule3={"5a": "1000"})
        l = w["lines"]
        self.assertEqual((l["5"], l["11"], l["13"], l["14"], line15),
                         ("2625.00", "0.00", "2625.00", "3975.00", 100000))

    def test_three_children_payroll_taxes_win(self):
        # 5 = 15% x 500 = 75; 9 = 229.50 + 1,000 = 1,229.50; 11 = 1,229.50 > 75; 13 = 1,229.50.
        _, w = credit_limit_worksheet_b(line12_8812="6600", ctc_children=3, earned_income="3000",
                                        ss_medicare_withheld="229.50", schedule1_line15="1000")
        self.assertEqual((w["lines"]["5"], w["lines"]["12"], w["lines"]["14"]),
                         ("75.00", "1229.50", "5370.50"))

    def test_fewer_than_three_children_skip_lines_7_to_10(self):
        _, w = credit_limit_worksheet_b(line12_8812="4400", ctc_children=2, earned_income="10000",
                                        ss_medicare_withheld="765")
        self.assertEqual((w["skipped_lines"], w["lines"]["11"], w["lines"]["13"]),
                         (["7", "8", "9", "10"], "0.00", "1125.00"))

    def test_refusals(self):
        base = dict(line12_8812="1", ctc_children=1, earned_income="1", ss_medicare_withheld="0")
        for extra in ({"form2555": True}, {"additional_medicare_or_rrta": True},
                      {"puerto_rico_resident": True}, {"schedule3": {"1": "5"}}, {"ctc_children": 0}):
            with self.assertRaises(WorkpaperError):
                credit_limit_worksheet_b(**{**base, **extra})


class CreditLimitWorksheetATests(unittest.TestCase):
    def test_with_worksheet_b(self):
        # 1 = 4,000; 2 = 300 (line 2) + 200 (line 4) = 500; 3 = 3,500; 4 = 1,000; 5 = 2,500.
        amt, l = credit_limit_worksheet_a(form1040_line18="4000", schedule3={"2": "300", "4": "200"},
                                          worksheet_b_line15=100000)
        self.assertEqual((l["2"], l["3"], l["5"], amt), ("500.00", "3500.00", "2500.00", 250000))

    def test_without_worksheet_b_and_line_checks(self):
        amt, _ = credit_limit_worksheet_a(form1040_line18="1500", schedule3={"6m": "100"})
        self.assertEqual(amt, 140000)
        with self.assertRaises(WorkpaperError):
            credit_limit_worksheet_a(form1040_line18="100", schedule3={"5a": "1"})   # 5a is Worksheet B's
        with self.assertRaises(WorkpaperError):
            credit_limit_worksheet_a(form1040_line18="100", schedule3={"1": "200"})


if __name__ == "__main__":
    unittest.main()
