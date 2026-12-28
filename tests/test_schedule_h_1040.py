"""Tests for 2025 Schedule H (Form 1040), Household Employment Taxes."""
import unittest

from taxora.diagnostics import DiagnosticError
from taxora.schedule_h_1040 import schedule_h


def run(**kw):
    args = dict(line_a=True, line1="10000", line3="10000", line5="0", line7="0", line9=True,
                line10=True, line11=True, line12=True, line13="CA", line14="100", line15="7000",
                line27_required_1040=True, reviewed=True)
    args.update(kw)
    return schedule_h(**args)


class ScheduleHScreeningTests(unittest.TestCase):
    def test_line_c_no_stops_without_filing(self):
        r = schedule_h(line_a=False, line_b=False, line_c=False, reviewed=True)
        self.assertTrue(r["stop"])
        self.assertIn("Line C is No", r["stop_reason"])
        self.assertIsNone(r["section"])
        self.assertEqual((r["line8"], r["line26"], r["futa_tax"]), ("0.00", "0.00", "0.00"))
        self.assertIsNone(r["schedule2_line9"])
        self.assertIsNone(r["part_iv_required"])

    def test_line_c_yes_skips_lines_1_through_9_and_goes_to_part_ii(self):
        # Line C Yes: no Part I wages; Section A 0.6% of 7,000 = 42.00; line 25 = -0-.
        r = run(line_a=False, line_b=False, line_c=True, line1="99999", line3="99999", line7="999",
                line9=None, line13="TX", line14="0% rate", line15="7000")
        self.assertEqual(r["section"], "A")
        self.assertEqual([r["lines"][str(n)] for n in range(1, 9)], ["0.00"] * 8)
        self.assertEqual((r["line16"], r["lines"]["25"], r["line26"]), ("42.00", "0.00", "42.00"))
        self.assertEqual(r["schedule2_line9"], "42.00")
        self.assertFalse(r["stop"])

    def test_line_b_yes_skips_line_c_and_uses_line_7(self):
        # A No, B Yes: lines 1-6 are zero; line 8 = withholding 125.00; line 9 No stops.
        r = run(line_a=False, line_b=True, line_c=None, line1="99999", line3="99999",
                line5="99999", line7="125", line9=False)
        self.assertEqual(r["line_b"], True)
        self.assertIsNone(r["line_c"])
        self.assertEqual([r["lines"][str(n)] for n in range(1, 8)], ["0.00"] * 6 + ["125.00"])
        self.assertEqual((r["line8"], r["line25"], r["line26"]), ("125.00", "125.00", "125.00"))
        self.assertEqual(r["schedule2_line9"], "125.00")
        self.assertIn("Line 9 is No", r["stop_reason"])

    def test_line_9_no_stops_after_part_i_and_routes_line_8(self):
        # Part I: 10,000 x 12.4% = 1,240; x 2.9% = 290; withholding 110 -> 1,640.
        r = run(line1="10000", line3="10000", line5="0", line7="110", line9=False,
                line10=None, line11=None, line12=None)
        self.assertEqual((r["lines"]["2"], r["lines"]["4"], r["lines"]["6"]), ("1240.00", "290.00", "0.00"))
        self.assertEqual((r["line8"], r["line26"], r["futa_tax"]), ("1640.00", "1640.00", "0.00"))
        self.assertEqual(r["schedule2_line9"], "1640.00")
        self.assertTrue(r["stop"])

    def test_line_a_yes_ignores_absent_b_and_c_and_computes_full_return(self):
        # Line 2 1,240; line 4 290; line 6 0.9% of 10,000 = 90; line 7 100 -> line 8 1,720.
        # Section A line 16 = 0.6% of 7,000 = 42; line 26 = 1,762.
        r = run(line1="10000", line3="10000", line5="10000", line7="100", line9=True,
                line13="CA", line14="110", line15="7000")
        self.assertEqual(r["line_a"], True)
        self.assertEqual((r["lines"]["2"], r["lines"]["4"], r["lines"]["6"], r["lines"]["7"]),
                         ("1240.00", "290.00", "90.00", "100.00"))
        self.assertEqual((r["line8"], r["line16"], r["line26"]), ("1720.00", "42.00", "1762.00"))
        self.assertEqual(r["lines"]["25"], "1720.00")
        self.assertEqual(r["schedule2_line9"], "1762.00")
        self.assertFalse(r["stop"])


class ScheduleHSectionBAndWorksheets(unittest.TestCase):
    def test_section_b_state_columns_and_line_19_through_24(self):
        # CA row: b=7,000, d=1.5%: e=378.00, f=105.00, g=273.00, h=105.00.
        # TX row: b=3,000, d=5.4%: e=162.00, f=162.00, g=0.00, h=162.00.
        # line 18g=273, 18h=267, line 19=540; line 20=10,000 -> line 21=600, line 22=540.
        r = run(line1="4000", line3="4000", line5="0", line7="0", line9=True,
                line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "7000", "rate": "0.015", "contributions": "105"},
                            {"state": "TX", "wages": "3000", "rate": "0.054", "contributions": "162"}],
                line20="10000", line13=None, line14="0", line15="0")
        self.assertEqual(r["section"], "B")
        rows = r["state_rows"]
        self.assertEqual((rows[0]["e"], rows[0]["f"], rows[0]["g"], rows[0]["h"]),
                         ("378.00", "105.00", "273.00", "105.00"))
        self.assertEqual((rows[1]["e"], rows[1]["f"], rows[1]["g"], rows[1]["h"]),
                         ("162.00", "162.00", "0.00", "162.00"))
        self.assertEqual((r["line18g"], r["line18h"], r["line19"]), ("273.00", "267.00", "540.00"))
        self.assertEqual((r["lines"]["21"], r["line22"]), ("600.00", "540.00"))
        self.assertEqual((r["line23"], r["line24"]), ("540.00", "60.00"))
        # Part I 4,000 x 12.4% = 496.00; x 2.9% = 116.00 -> line 8 612.00; line 26 672.00.
        self.assertEqual((r["line8"], r["line26"]), ("612.00", "672.00"))
        self.assertIsNone(r["worksheet_1"])
        self.assertIsNone(r["worksheet_2"])

    def test_line_19_and_23_cap_at_5_4_percent_of_line_20(self):
        # State contributions 700 exceed line 22 (540); line 23 is capped at 540.
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "10000", "rate": "0.054", "contributions": "700"}],
                line20="10000", line13=None, line14="0", line15="0")
        self.assertEqual((r["line19"], r["line22"], r["line23"], r["line24"]),
                         ("700.00", "540.00", "540.00", "60.00"))

    def test_late_contributions_worksheet_1_reduces_the_credit(self):
        # line19 300, line22 540; late 100: line3 240, line5 100, line6 90, line7 390,
        # line8 min(540, 390)=390; line 23 = 390; line 24 = 600 - 390 = 210.
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "10000", "rate": "0.054", "contributions": "300"}],
                line20="10000", late_contributions="100", line13=None, line14="0", line15="0")
        self.assertEqual((r["line19"], r["line22"]), ("300.00", "540.00"))
        self.assertEqual(r["worksheet_1"], {
            "line1": "540.00", "line2": "300.00", "line3": "240.00", "line4": "100.00",
            "line5": "100.00", "line6": "90.00", "line7": "390.00", "line8": "390.00"})
        self.assertEqual((r["line23"], r["line24"]), ("390.00", "210.00"))

    def test_credit_reduction_state_worksheet_2(self):
        # Base credit 540; CA reduction 7,000 x 1.2% = 84; VI 2,000 x 4.5% = 90.
        # Worksheet 2 line 5 = 540 - 174 = 366; line 24 = 600 - 366 = 234.
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "10000", "rate": "0.054", "contributions": "540"}],
                line20="10000", line13=None, line14="0", line15="0",
                credit_reduction_rows=[{"state": "CA", "futa_wages": "7000"},
                                       {"state": "VI", "futa_wages": "2000"}])
        self.assertEqual(r["worksheet_2"], {
            "line1": "540.00", "line2": "10000.00", "line4": "174.00", "line5": "366.00",
            "rows": [{"state": "CA", "futa_wages": "7000.00", "rate": "0.012", "credit_reduction": "84.00"},
                     {"state": "VI", "futa_wages": "2000.00", "rate": "0.045", "credit_reduction": "90.00"}]})
        self.assertEqual((r["line23"], r["line24"]), ("366.00", "234.00"))

    def test_late_contributions_and_credit_reduction_are_applied_in_order(self):
        # Worksheet 1 line 8 = 390; then Worksheet 2 subtracts 84 -> line 23 306; line 24 294.
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "10000", "rate": "0.054", "contributions": "300"}],
                line20="10000", late_contributions="100", line13=None, line14="0", line15="0",
                credit_reduction_rows=[{"state": "CA", "futa_wages": "7000"}])
        self.assertEqual(r["worksheet_2"]["line1"], "390.00")
        self.assertEqual((r["line23"], r["line24"]), ("306.00", "294.00"))

    def test_credit_reduction_cannot_make_line_23_negative(self):
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "100", "rate": "0.054", "contributions": "5.40"}],
                line20="100", line13=None, line14="0", line15="0",
                credit_reduction_rows=[{"state": "VI", "futa_wages": "1000"}])
        self.assertEqual((r["line23"], r["line24"]), ("0.00", "6.00"))


class ScheduleHRoundingAndRefusalTests(unittest.TestCase):
    def test_round_half_up_to_cents_on_each_printed_line(self):
        # 3.75 x 12.4% = 0.465 -> 0.47; 0.50 x 2.9% = 0.0145 -> 0.01.
        r = run(line1="3.75", line3="0.50", line5="1.50", line7="0", line9=False)
        self.assertEqual((r["lines"]["2"], r["lines"]["4"], r["lines"]["6"]),
                         ("0.47", "0.01", "0.01"))
        self.assertEqual(r["line8"], "0.49")

    def test_section_b_row_columns_round_half_up(self):
        # e = 0.05 x 0.054 = 0.0027 -> 0.00; f = 0.05 x 0.10 = 0.005 -> 0.01; g = 0.
        r = run(line10=False, line11=True, line12=True,
                state_rows=[{"state": "CA", "wages": "0.05", "rate": "0.10", "contributions": "0"}],
                line20="0.05", line13=None, line14="0", line15="0")
        row = r["state_rows"][0]
        self.assertEqual((row["e"], row["f"], row["g"]), ("0.00", "0.01", "0.00"))
        self.assertEqual((r["lines"]["21"], r["line22"]), ("0.00", "0.00"))

    def test_non_1040_filer_gets_part_iv_flag_not_schedule_2_amount(self):
        r = run(line9=False, line27_required_1040=False)
        self.assertIsNone(r["schedule2_line9"])
        self.assertTrue(r["part_iv_required"])

    def test_zero_tax_stop_does_not_need_line_27(self):
        r = schedule_h(line_a=False, line_b=False, line_c=False, reviewed=True)
        self.assertIsNone(r["part_iv_required"])

    def assertRefused(self, regex, **kw):
        if kw.get("line10") is False and "line13" not in kw:
            kw.update(line13=None, line14="0", line15="0")
        with self.assertRaises(DiagnosticError) as caught:
            run(**kw)
        self.assertRegex(str(caught.exception), regex)

    def test_review_and_year_required(self):
        with self.assertRaises(DiagnosticError):
            schedule_h(line_a=False, line_b=False, line_c=False, reviewed=False)
        self.assertRefused("built for 2025", tax_year=2024)

    def test_screening_answers_are_required(self):
        with self.assertRaises(DiagnosticError) as caught:
            schedule_h(reviewed=True)
        self.assertIn("line A", str(caught.exception))
        with self.assertRaises(DiagnosticError) as caught:
            schedule_h(line_a=False, reviewed=True)
        self.assertIn("line B", str(caught.exception))
        with self.assertRaises(DiagnosticError) as caught:
            schedule_h(line_a=False, line_b=False, reviewed=True)
        self.assertIn("line C", str(caught.exception))
        self.assertRefused("line 9", line9=None)

    def test_negative_and_malformed_amounts_are_refused(self):
        self.assertRefused("cannot be negative", line1="-1")
        self.assertRefused("at most two decimals", line3="1.234")
        self.assertRefused("must be an amount", line7="abc")
        self.assertRefused("cannot be negative", line15="-5")
        self.assertRefused("cannot be negative", state_rows=[{"state": "CA", "wages": "-1", "rate": "0.02", "contributions": "0"}], line10=False)
        self.assertRefused("cannot be negative", late_contributions="-1", line10=False)

    def test_state_rows_and_section_selection_are_validated(self):
        self.assertRefused("at least one state row", line10=False, line13=None, line14="0", line15="0")
        self.assertRefused("two-letter state", line13="California")
        self.assertRefused("rate is required", line10=False, line13=None, line14="0", line15="0",
                           state_rows=[{"state": "CA", "wages": "1000", "contributions": "10"}])
        self.assertRefused("from 0 to 1", line10=False, line13=None, line14="0", line15="0",
                           state_rows=[{"state": "CA", "wages": "1000", "rate": "1.2", "contributions": "10"}])
        self.assertRefused("unknown field", line10=False, line13=None, line14="0", line15="0",
                           state_rows=[{"state": "CA", "wages": "1000", "rate": "0.02", "contributions": "10", "extra": "1"}])
        self.assertRefused("not used when Section B", line10=False, line11=True, line12=True, line13="CA", line14="0", line15="0")
        self.assertRefused("Section A uses one state", line13="CA", line14="0", line15="7000",
                           state_rows=[{"state": "CA", "wages": "7000", "rate": "0.02", "contributions": "140"}])
        self.assertRefused("two-letter state", line10=False, line11=True, line12=True, line13=None, line14="0", line15="0",
                           credit_reduction_rows=[{"state": "ZZ", "futa_wages": "7000"}],
                           state_rows=[{"state": "CA", "wages": "7000", "rate": "0.02", "contributions": "140"}])

    def test_line_c_skips_line_9_and_answer_conflicts_refuse(self):
        self.assertRefused("Line 9 is skipped", line_a=False, line_b=False, line_c=True, line9=True,
                           line13="CA", line14="0", line15="7000")
        self.assertRefused("Line B is skipped", line_b=False, line1="10000", line3="10000")
        self.assertRefused("Line C is skipped", line_c=False, line1="10000", line3="10000")
        self.assertRefused("Line C is skipped", line_a=False, line_b=True, line_c=True, line7="100", line9=False)
        self.assertRefused("line 27", line27_required_1040=None)

    def test_sources_are_reported(self):
        r = run()
        self.assertEqual(r["sources"]["form"]["sha256"],
                         "d04de932bd7d960ba09b3a913cde9bf35c1deec34c5c9b51cdff8c0b1bfdf83a")
        self.assertEqual(r["sources"]["instructions"]["sha256"],
                         "3e4b07dd0867386395ea6bd162e5c2cbc172cbd350dcee66d1eaf1ea05e67f7a")
        self.assertEqual(r["tax_year"], 2025)


if __name__ == "__main__":
    unittest.main()
