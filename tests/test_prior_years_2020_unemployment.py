"""2020 unemployment compensation exclusion (ARPA sec. 9042 / IRC sec. 85(c)).

Hand-checked against the revised 2020 Instructions for Form 1040,
references/federal/irs/2020/i1040gi--2020.pdf (Apr 13, 2021; SHA-256
985cb0c1a16ae7fd19cb5e0b40a9730a4fe939f68428e92139ce19d3844b7538):
- "What's New" page 6: up to $10,200 excluded when modified AGI is less than
  $150,000; the threshold applies to every filing status; each spouse on a
  joint return may exclude up to $10,200.
- Schedule 1 line 7 note page 87: $20,000 taxpayer + $5,000 spouse = $25,000 on
  line 7 and $15,200 on line 8 as a negative amount.
- Unemployment Compensation Exclusion Worksheet page 88: modified AGI = Form
  1040 lines 1 through 7 + Schedule 1 lines 1 through 6 + Schedule 1 line 8
  (not reduced by the exclusion) - Form 1040 line 10c. Schedule 1 line 7 is
  left out of modified AGI because the test is determined without regard to
  section 85 (ARPA sec. 9042(a), IRC sec. 85(c)(2)(B)). Line 11 puts line 3
  less the exclusion on Schedule 1 line 8 (negative in parentheses).
"""
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e

Y = 2020


class UnemploymentExclusionTests(unittest.TestCase):
    def test_single_low_unemployment_is_fully_excluded(self):
        result = e.form1040(Y, "single", lines={"1": "30000"}, schedules={1: {"7": "5000"}})
        detail = result["unemployment_exclusion"]
        self.assertEqual((detail["line1"], detail["modified_agi"], detail["excluded"]),
                         (D("30000.00"), D("30000.00"), D("5000.00")))
        self.assertEqual(result["schedules"][1]["7"], D("5000.00"))
        self.assertEqual(result["schedules"][1]["8"], D("-5000.00"))
        self.assertEqual(result["schedules"][1]["9"], D("0.00"))
        self.assertEqual(result["lines"]["8"], D("0.00"))
        self.assertEqual(result["lines"]["11"], D("30000.00"))
        self.assertEqual(result["lines"]["15"], D("17600.00"))
        self.assertEqual(result["lines"]["16"], e.tax(Y, "single", "17600"))

    def test_single_exclusion_capped_at_10200(self):
        result = e.form1040(Y, "single", schedules={1: {"7": "15000"}})
        self.assertEqual(result["unemployment_exclusion"]["excluded"], D("10200.00"))
        self.assertEqual(result["schedules"][1]["8"], D("-10200.00"))
        self.assertEqual(result["schedules"][1]["9"], D("4800.00"))
        self.assertEqual(result["lines"]["8"], D("4800.00"))
        self.assertEqual(result["lines"]["11"], D("4800.00"))
        self.assertEqual(result["lines"]["15"], D("0.00"))

    def test_mfj_example_from_instructions(self):
        # $20,000 taxpayer + $5,000 spouse = $25,000 line 7; $5,000 + $10,200 = $15,200
        # excluded and shown on Schedule 1 line 8 as -15,200; $25,000 - $15,200 = $9,800.
        result = e.form1040(Y, "mfj", schedules={1: {"7": "25000"}}, unemployment_spouse="5000")
        detail = result["unemployment_exclusion"]
        self.assertEqual((detail["taxpayer_unemployment"], detail["spouse_unemployment"],
                          detail["excluded"]), (D("10200.00"), D("5000.00"), D("15200.00")))
        self.assertEqual(result["schedules"][1]["7"], D("25000.00"))
        self.assertEqual(result["schedules"][1]["8"], D("-15200.00"))
        self.assertEqual(result["schedules"][1]["9"], D("9800.00"))
        self.assertEqual(result["lines"]["8"], D("9800.00"))
        self.assertEqual(result["lines"]["11"], D("9800.00"))
        self.assertEqual(result["lines"]["15"], D("0.00"))

    def test_mfj_both_spouses_at_the_cap(self):
        result = e.form1040(Y, "mfj", schedules={1: {"7": "30000"}}, unemployment_spouse="15000")
        detail = result["unemployment_exclusion"]
        self.assertEqual((detail["taxpayer_unemployment"], detail["spouse_unemployment"],
                          detail["excluded"]), (D("10200.00"), D("10200.00"), D("20400.00")))
        self.assertEqual(result["schedules"][1]["8"], D("-20400.00"))
        self.assertEqual(result["schedules"][1]["9"], D("9600.00"))

    def test_mfj_total_at_or_below_10200_needs_no_spouse_split(self):
        result = e.form1040(Y, "mfj", schedules={1: {"7": "8000"}})
        self.assertEqual(result["unemployment_exclusion"]["excluded"], D("8000.00"))
        self.assertEqual(result["schedules"][1]["8"], D("-8000.00"))
        self.assertEqual(result["schedules"][1]["9"], D("0.00"))

    def test_mfj_over_10200_without_spouse_amount_refuses(self):
        with self.assertRaisesRegex(e.PriorYearError, "unemployment_spouse"):
            e.form1040(Y, "mfj", schedules={1: {"7": "15000"}})

    def test_spouse_amount_checks(self):
        with self.assertRaisesRegex(e.PriorYearError, "cannot be more than the total"):
            e.form1040(Y, "mfj", schedules={1: {"7": "15000"}}, unemployment_spouse="15000.01")
        with self.assertRaisesRegex(e.PriorYearError, "only for a joint return"):
            e.form1040(Y, "single", schedules={1: {"7": "15000"}}, unemployment_spouse="0")

    def test_threshold_is_less_than_150000_for_every_status(self):
        # Modified AGI is exactly $150,000: no exclusion.
        at_limit = e.form1040(Y, "single", lines={"1": "150000"}, schedules={1: {"7": "5000"}})
        self.assertEqual(at_limit["unemployment_exclusion"]["modified_agi"], D("150000.00"))
        self.assertEqual(at_limit["unemployment_exclusion"]["excluded"], D("0.00"))
        self.assertEqual(at_limit["schedules"][1].get("8", D("0.00")), D("0.00"))
        self.assertEqual(at_limit["schedules"][1]["9"], D("5000.00"))
        self.assertEqual(at_limit["lines"]["11"], D("155000.00"))
        # One dollar less: the full $10,200 exclusion applies.
        below = e.form1040(Y, "single", lines={"1": "149999"}, schedules={1: {"7": "15000"}})
        self.assertEqual(below["unemployment_exclusion"]["excluded"], D("10200.00"))
        # The $150,000 threshold is the same for married filing jointly.
        mfj_at_limit = e.form1040(Y, "mfj", lines={"1": "150000"}, schedules={1: {"7": "8000"}})
        self.assertEqual(mfj_at_limit["unemployment_exclusion"]["excluded"], D("0.00"))
        # Same threshold for head of household and married filing separately.
        for status in ("hoh", "mfs", "qss"):
            row = e.form1040(Y, status, lines={"1": "150000"}, schedules={1: {"7": "8000"}})
            self.assertEqual(row["unemployment_exclusion"]["excluded"], D("0.00"), status)
            row = e.form1040(Y, status, lines={"1": "149999"}, schedules={1: {"7": "15000"}})
            self.assertEqual(row["unemployment_exclusion"]["excluded"], D("10200.00"), status)

    def test_schedule1_line7_is_not_in_modified_agi_per_worksheet(self):
        # Worksheet lines 1-2 leave out Schedule 1 line 7; the test is determined
        # without regard to section 85 (IRC 85(c)(2)(B)).
        result = e.form1040(Y, "single", lines={"1": "140000"}, schedules={1: {"7": "25000"}})
        self.assertEqual(result["unemployment_exclusion"]["modified_agi"], D("140000.00"))
        self.assertEqual(result["unemployment_exclusion"]["excluded"], D("10200.00"))
        self.assertEqual(result["lines"]["11"], D("154800.00"))

    def test_schedule1_other_income_and_adjustments_enter_modified_agi(self):
        # Line 2: Schedule 1 lines 1-6; line 3: Schedule 1 line 8 other income; line 5: 10c.
        with_business = e.form1040(Y, "single", lines={"1": "140000"},
                                   schedules={1: {"3": "5000", "7": "20000"}})
        d = with_business["unemployment_exclusion"]
        self.assertEqual((d["line1"], d["line2"], d["line3"], d["modified_agi"], d["excluded"]),
                         (D("140000.00"), D("5000.00"), D("0.00"), D("145000.00"), D("10200.00")))
        over = e.form1040(Y, "single", lines={"1": "140000"},
                          schedules={1: {"3": "10001", "7": "20000"}})
        self.assertEqual(over["unemployment_exclusion"]["modified_agi"], D("150001.00"))
        self.assertEqual(over["unemployment_exclusion"]["excluded"], D("0.00"))
        # Line 10c (Schedule 1 line 22 plus Form 1040 line 10b) reduces modified AGI.
        # 155,000 wages - 5,000 penalty - 300 charitable = 149,700.
        with_adjustments = e.form1040(Y, "single", lines={"1": "155000", "10b": "300"},
                                      schedules={1: {"7": "20000", "17": "5000"}})
        d = with_adjustments["unemployment_exclusion"]
        self.assertEqual((d["line5"], d["modified_agi"], d["excluded"]),
                         (D("5300.00"), D("149700.00"), D("10200.00")))

    def test_other_income_on_line8_is_reduced_by_the_exclusion(self):
        # Worksheet line 3 is Schedule 1 line 8 before the exclusion; line 11 puts
        # line 3 - exclusion on Schedule 1 line 8 (negative if below zero).
        result = e.form1040(Y, "single", schedules={1: {"7": "15000", "8": "1000"}})
        d = result["unemployment_exclusion"]
        self.assertEqual((d["line3"], d["modified_agi"], d["excluded"]),
                         (D("1000.00"), D("1000.00"), D("10200.00")))
        self.assertEqual(result["schedules"][1]["8"], D("-9200.00"))
        self.assertEqual(result["schedules"][1]["9"], D("5800.00"))
        self.assertEqual(result["lines"]["8"], D("5800.00"))
        self.assertEqual(result["lines"]["11"], D("5800.00"))

    def test_reviewed_override_leaves_caller_figure_alone(self):
        # A caller who already completed the worksheet enters the final line 8.
        result = e.form1040(Y, "single", schedules={1: {"7": "15000", "8": "-10200"}},
                            unemployment_exclusion_reviewed=True)
        self.assertNotIn("unemployment_exclusion", result)
        self.assertEqual(result["schedules"][1]["8"], D("-10200.00"))
        self.assertEqual(result["schedules"][1]["9"], D("4800.00"))
        self.assertEqual(result["lines"]["8"], D("4800.00"))

    def test_no_unemployment_adds_no_exclusion_detail(self):
        result = e.form1040(Y, "single", lines={"1": "30000"})
        self.assertNotIn("unemployment_exclusion", result)

    def test_pin_and_rule_data(self):
        from taxora.prior_years import y2020
        rules = y2020.DATA["unemployment_exclusion"]
        self.assertEqual((rules["each_spouse_max"], rules["agi_threshold"]),
                         (D("10200.00"), D("150000.00")))
        self.assertEqual(rules["source_sha256"],
                         "985cb0c1a16ae7fd19cb5e0b40a9730a4fe939f68428e92139ce19d3844b7538")
        self.assertIn("pages 6, 87-88", rules["source"])


if __name__ == "__main__":
    unittest.main()
