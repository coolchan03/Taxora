"""Schedule 1 line 15 has one source in the 2025 income chain.

Without a Schedule SE result, line 15 is the payroll self-employment deduction (unchanged).
With a Schedule SE result (line 13) for the return person, line 15 is that line 13, the
payroll workpaper takes its SE tax from the same result, and activity rows for that person
are refused. A hand-entered line 15 is refused in both routes.

Hand check (single, W-2 Social Security wages 50,000, Schedule C line 31 8,550.00, other
income line 8 20,000.00, Social Security benefits 20,000.00):
  Schedule SE line 12 = 1,208.08, line 13 = 604.04 = Schedule 1 line 15.
  Adjustments 604.04; provisional income = 10,000.00 + 20,000.00 - 604.04 = 29,395.96.
  Worksheet line 6 (adjustments) = 604.04. Taxable SS: (29,395.96 - 25,000) / 2 = 2,197.98 (below the 9,000 second threshold, so 50%
  band only, and 2,197.98 is less than 85% of 20,000 = 17,000). Line 9 = 22,197.98.
  Line 11a = 22,197.98 - 604.04 = 21,593.94.
"""
import unittest

from taxora.individual_payroll import WorkpaperError
from taxora.individual_income import calculate as income
from test_individual_payroll import w, a as business
from test_individual_payroll import req as payroll_fixture
from test_individual_retirement_income import income_fixture, ir, ipins
from test_individual_settlement_schedules import se_for, WS

SS_EXPECTED = "2197.98"
VALS = {"8": "20000"}


def joined(**kw):
    pay = payroll_fixture(ws=WS, aa=[])
    return income_fixture(pay=pay, vals=VALS, expected_ss=SS_EXPECTED, se=se_for(), **kw)


def activity():
    pay = payroll_fixture(ws=WS, aa=[business("c", "p1", "8550.00")])
    return income_fixture(pay=pay, vals=VALS, expected_ss=SS_EXPECTED)


class ScheduleSeLineFifteen(unittest.TestCase):
    def test_joined_route_matches_the_activity_route_to_the_cent(self):
        base = ir(activity())
        r = ir(joined(), schedule_se=se_for(), se_owner="p1")
        self.assertEqual(r["1040_line_candidates"], base["1040_line_candidates"])
        self.assertEqual(r["schedule1_adjustment_candidates"], base["schedule1_adjustment_candidates"])
        self.assertEqual(r["social_security"], base["social_security"])
        self.assertEqual(r["payroll"], base["payroll"])

    def test_hand_checked_values(self):
        r = ir(joined(), schedule_se=se_for(), se_owner="p1")
        self.assertEqual(r["schedule1_adjustment_candidates"]["15"], "604.04")
        self.assertEqual(r["social_security"]["line_candidates"]["6"], "604.04")
        self.assertEqual(r["1040_line_candidates"]["6b"], "2197.98")
        self.assertEqual(r["1040_line_candidates"]["9"], "22197.98")
        self.assertEqual(r["1040_line_candidates"]["11a"], "21593.94")
        self.assertEqual(r["payroll"]["schedule1.15"], "604.04")
        self.assertFalse(r["can_file"])

    def test_no_schedule_se_keeps_payroll_route(self):
        r = ir(activity())
        self.assertEqual(r["schedule1_adjustment_candidates"]["15"], "604.04")
        self.assertEqual(r["1040_line_candidates"]["11a"], "21593.94")

    def test_schedule_se_needs_its_owner(self):
        with self.assertRaisesRegex(WorkpaperError, "needs se_owner"):
            ir(joined(), schedule_se=se_for())

    def test_schedule_se_input_must_be_a_schedule_se_result(self):
        with self.assertRaisesRegex(WorkpaperError, "taxora.schedule_se.schedule_se"):
            ir(joined(), schedule_se={"form": "Schedule C"}, se_owner="p1")

    def test_double_entry_with_activity_rows_is_refused_with_guidance(self):
        pay = payroll_fixture(ws=WS, aa=[business("c", "p1", "8550.00")])
        t = income_fixture(pay=pay, vals=VALS, expected_ss=SS_EXPECTED)
        with self.assertRaisesRegex(WorkpaperError, "Double entry.*Remove the activity rows"):
            ir(t, schedule_se=se_for(), se_owner="p1")

    def test_hand_entered_line_fifteen_is_refused_on_both_routes(self):
        for t, kw in ((activity(), {}), (joined(), {"schedule_se": se_for(), "se_owner": "p1"})):
            t[0]["adjustments"].append(dict(line="15", amount="604.04", source_document_id="adjust:15", reviewed=True))
            with self.assertRaisesRegex(WorkpaperError, "computed, not entered"):
                ir(t, **kw)


if __name__ == "__main__":
    unittest.main()
