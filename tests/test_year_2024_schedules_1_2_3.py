"""2024 Schedules 1-3, checked by hand against the 2024 forms and i1040gi--2024.pdf worksheets."""
import unittest

from taxora.individual_schedules_2_3 import ScheduleError, schedule2, schedule3
from taxora.individual_payroll import WorkpaperError
from taxora.schedule1_1040 import educator_expenses, ira_deduction, schedule1, student_loan_interest


def person(covered=True, age_50=False, contribution="7000"):
    return dict(covered=covered, age_50=age_50, contribution=contribution)


class Schedule1For2024(unittest.TestCase):
    def test_ira_single_phaseout(self):
        # Line 6 = 87,000 - 82,000 = 5,000; 70% = 3,500.
        total, w = ira_deduction("single", "82000", "0", person(), earned_wages="82000",
                                 earned_self_employment="0", year=2024)
        self.assertEqual((w["2a"], total), ("87000.00", 350_000))
        # The same facts in 2025 use 89,000: line 6 = 7,000, 70% = 4,900.
        self.assertEqual(ira_deduction("single", "82000", "0", person(), earned_wages="82000",
                                       earned_self_employment="0")[0], 490_000)

    def test_ira_joint_uncovered_spouse(self):
        # You: 143,000 - 133,000 = 10,000 < 20,000, 35% = 3,500. Spouse: 240,000 - 133,000 >= 10,000, full 7,000.
        total, w = ira_deduction("mfj", "133000", "0", person(), person(covered=False),
                                 earned_wages="133000", earned_self_employment="0", year=2024)
        self.assertEqual((w["2a"], w["2b"], total), ("143000.00", "240000.00", 1_050_000))

    def test_ira_no_plan_age_50_and_joint_floor(self):
        self.assertEqual(ira_deduction("single", "0", "0", person(covered=False, age_50=True, contribution="9000"),
                                       earned_wages="50000", earned_self_employment="0", year=2024)[0], 800_000)
        with self.assertRaisesRegex(WorkpaperError, "floor"):
            ira_deduction("mfj", "13999", "0", person(), person(), earned_wages="13999",
                          earned_self_employment="0", year=2024)

    def test_student_loan_phaseout(self):
        # 87,500 - 80,000 = 7,500; / 15,000 = .500; 2,500 - 1,250.
        deduction, w = student_loan_interest("single", "3000", "87500", "0", year=2024)
        self.assertEqual((w["5"], w["7"], deduction), ("80000.00", "0.500", 125_000))
        # Joint: 180,000 - 165,000 = 15,000; / 30,000 = .500; 1,000 - 500.
        self.assertEqual(student_loan_interest("mfj", "1000", "180000", "0", year=2024)[0], 50_000)

    def test_schedule_totals_use_2024_worksheets(self):
        r = schedule1("single", {"3": "20000", "8a": "1000", "8b": "500"}, {"18": "100"},
                      educators=["450"], student_loan={"interest_paid": "2500"},
                      form1040_other_income="68500", year=2024)
        # Line 9 = -500, line 10 = 19,500; 1040 line 9 = 88,000; SLI line 3 = 400, line 4 = 87,600;
        # 7,600/15,000 = .507 (rounded); 2,500 - 1,267.50 = 1,232.50; line 26 = 300 + 100 + 1,232.50.
        self.assertEqual((r["lines"]["10"], r["lines"]["11"], r["lines"]["21"], r["lines"]["26"]),
                         ("19500.00", "300.00", "1232.50", "1632.50"))

    def test_unbuilt_year_is_refused(self):
        for call in (lambda: schedule1("single", {}, {}, year=2023),
                     lambda: educator_expenses(["1"], "single", year=2026)):
            with self.assertRaisesRegex(WorkpaperError, "not built"):
                call()


class Schedules2And3For2024(unittest.TestCase):
    def test_schedule2_totals(self):
        r = schedule2({"1a": "100", "2": "900", "4": "1413", "5": "10", "6": "20", "8": "50",
                       "10": "500", "17c": "40", "20": "999"}, year=2024)
        # 3 = 1,000; 7 = 30; 18 = 40; 21 = 1413+50+500+30+40 (line 20 is not in line 21).
        self.assertEqual((r["1z"], r["3"], r["7"], r["18"], r["21"]),
                         ("100.00", "1000.00", "30.00", "40.00", "2033.00"))

    def test_schedule3_totals_and_reserved_line(self):
        r = schedule3({"1": "100", "3": "200", "5a": "300", "6a": "40", "6m": "5", "10": "1000",
                       "13d": "7"}, year=2024)
        self.assertEqual((r["7"], r["8"], r["14"], r["15"]), ("45.00", "645.00", "7.00", "1007.00"))
        with self.assertRaisesRegex(ScheduleError, "reserved"):
            schedule3({"6e": "1"}, year=2024)

    def test_refusals(self):
        with self.assertRaisesRegex(ScheduleError, "2025 only"):
            schedule2({}, form5329={}, year=2024)
        with self.assertRaisesRegex(ScheduleError, "not built"):
            schedule3({}, year=2023)


if __name__ == "__main__":
    unittest.main()
