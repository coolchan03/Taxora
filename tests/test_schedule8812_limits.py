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


class Schedule8812LinesTests(unittest.TestCase):
    """Schedule 8812 (2025) lines 1-27: $2,200 / $500 per dependent, $400,000 / $200,000 threshold,
    line 10 to the next $1,000, 5% reduction, $1,700 per child refundable, $2,500 earned income floor,
    Part II-B with three or more children."""

    def test_phase_out_rounds_up_to_the_next_thousand(self):
        from taxora.schedule8812_limits import schedule8812
        r = schedule8812(filing_status="mfj", form1040_line11="410500", ctc_children=2, other_dependents=0,
                         line13=1_000_000, earned_income=41_050_000)
        l = r["lines"]
        self.assertEqual((l["10"], l["11"], l["12"], l["14"]), ("11000.00", "550.00", "3850.00", "3850.00"))
        self.assertEqual(r["1040_line_candidates"], {"19": "3850.00", "28": "0.00"})

    def test_part_ii_b_three_children(self):
        from taxora.schedule8812_limits import schedule8812
        r = schedule8812(filing_status="hoh", form1040_line11="10000", ctc_children=3, other_dependents=0,
                         line13=0, earned_income=1_000_000, ss_medicare_withheld="2000")
        l = r["lines"]
        self.assertTrue(r["part_ii_b_used"])
        self.assertEqual((l["16a"], l["16b"], l["17"], l["20"], l["25"], l["26"], l["27"]),
                         ("6600.00", "5100.00", "5100.00", "1125.00", "2000.00", "2000.00", "2000.00"))

    def test_dependent_counts(self):
        from taxora.schedule8812_limits import dependent_counts
        kid = {"age_at_year_end": 5, "qualifying_child": True, "us_citizen_national_or_resident": True,
               "tin": "valid_ssn"}
        deps = [kid, dict(kid, age_at_year_end=17), dict(kid, tin="itin"), dict(kid, tin="none")]
        self.assertEqual(dependent_counts(filer_tins=["valid_ssn"], dependents=deps),
                         (1, 2, ["line 4", "line 6", "line 6", "neither"]))
        # With no filer holding a valid SSN the child tax credit isn't allowed; the child counts on line 6.
        self.assertEqual(dependent_counts(filer_tins=["itin"], dependents=[kid])[:2], (0, 1))
