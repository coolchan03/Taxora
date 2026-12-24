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
                      {"puerto_rico_resident": "yes"}, {"schedule3": {"1": "5"}}, {"ctc_children": 0},
                      {"amt_rrta_worksheet": {"1": "5"}}):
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


class PuertoRicoAndRrtaWorksheet(unittest.TestCase):
    """Bona fide residents of Puerto Rico, Form 4563 and the Additional Medicare Tax and RRTA Tax
    Worksheet (i1040s8 2025 pages 2-3 and 9; f1040s8 2025 lines 2a-2d, 20 and 21)."""

    def setUp(self):
        from taxora.schedule8812_limits import schedule8812, additional_medicare_rrta_worksheet
        self.s8812, self.ws = schedule8812, additional_medicare_rrta_worksheet

    def test_puerto_rico_one_child_uses_part_ii_b(self):
        # AGI 30,000 + 10,000 excluded = 40,000; 12 = 2,200; 14 = 500; 17 = 1,700; earned 3,000: 20 = 75.
        # Part II-B: 21 = 229.50 (499R-2/W-2PR boxes 21 and 23), 25 = 229.50, 27 = 229.50.
        base = dict(filing_status="single", form1040_line11="30000", ctc_children=1, other_dependents=0,
                    line13=50000, earned_income=300000, ss_medicare_withheld="229.50")
        r = self.s8812(**base, puerto_rico_resident=True, puerto_rico_excluded="10000")
        self.assertEqual((r["lines"]["2a"], r["lines"]["2d"], r["lines"]["3"]), ("10000.00", "10000.00", "40000.00"))
        self.assertTrue(r["part_ii_b_used"])
        self.assertEqual((r["lines"]["20"], r["lines"]["25"], r["lines"]["27"]), ("75.00", "229.50", "229.50"))
        plain = self.s8812(**base)
        self.assertFalse(plain["part_ii_b_used"])
        self.assertEqual(plain["lines"]["27"], "75.00")
        with self.assertRaises(WorkpaperError):
            self.s8812(**base, puerto_rico_excluded="10000")

    def test_form4563_line_2c(self):
        # AGI 198,000 + Form 4563 line 15 5,000 = 203,000: line 10 = 3,000, line 11 = 150.
        r = self.s8812(filing_status="single", form1040_line11="198000", ctc_children=1, other_dependents=0,
                       line13=500000, earned_income=19800000, form4563_line15="5000")
        self.assertEqual((r["lines"]["2c"], r["lines"]["3"], r["lines"]["10"], r["lines"]["11"]),
                         ("5000.00", "203000.00", "3000.00", "150.00"))

    def test_rrta_worksheet_into_line_21(self):
        # Worksheet: 1 = 372, 2 = 87, 4 = 459, 6 = 459, 7 = 200, 16 = 659. Three children, MFJ, AGI 100,000,
        # line 13 = 1,000: 17 = 5,100; earned 6,000: 20 = 525 < 17, so Part II-B; 25 = 659; 27 = 659.
        amt, lines = self.ws({"1": "372", "2": "87", "7": "200"})
        self.assertEqual((amt, lines["6"], lines["16"]), (65900, "459.00", "659.00"))
        r = self.s8812(filing_status="mfj", form1040_line11="100000", ctc_children=3, other_dependents=0,
                       line13=100000, earned_income=600000, additional_medicare_or_rrta=True,
                       amt_rrta_worksheet={"1": "372", "2": "87", "7": "200"})
        self.assertEqual((r["lines"]["17"], r["lines"]["21"], r["lines"]["27"]), ("5100.00", "659.00", "659.00"))
        self.assertEqual(r["amt_rrta_worksheet"]["16"], "659.00")
        with self.assertRaises(WorkpaperError):
            self.ws({"1": "100", "5": "200"})
        with self.assertRaises(WorkpaperError):
            self.s8812(filing_status="mfj", form1040_line11="100000", ctc_children=3, other_dependents=0,
                       line13=100000, earned_income=600000, additional_medicare_or_rrta=True)

    def test_worksheet_b_puerto_rico(self):
        # 1 = 2,200; 2 = 1,700; 3 = 3,000; 5 = 75; PR and 5 < 1: 7 = 229.50, 11 = 229.50, 13 = 229.50,
        # 14 = 1,970.50. Not a Puerto Rico resident: 11 = 0, 13 = 75, 14 = 2,125.
        base = dict(line12_8812="2200", ctc_children=1, earned_income="3000", ss_medicare_withheld="229.50")
        _, r = credit_limit_worksheet_b(**base, puerto_rico_resident=True)
        self.assertEqual((r["lines"]["11"], r["lines"]["13"], r["lines"]["14"]), ("229.50", "229.50", "1970.50"))
        _, r = credit_limit_worksheet_b(**base)
        self.assertEqual((r["lines"]["11"], r["lines"]["13"], r["lines"]["14"]), ("0.00", "75.00", "2125.00"))
