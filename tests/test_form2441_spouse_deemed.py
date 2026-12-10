"""Form 2441 line 5 spouse deemed earned income (instructions, Lines 4 and 5). Hand arithmetic."""
import unittest

from taxora.form2441_spouse_deemed import Form2441SpouseError, spouse_earned_line5 as l5

NONE = [False] * 12
ZERO = ["0"] * 12


class SpouseDeemedEarned(unittest.TestCase):
    def test_no_student_or_disabled_months_uses_actual(self):
        self.assertEqual(l5(monthly_flags=NONE, monthly_actual=["1000"] + ["0"] * 11,
                            two_or_more_qualifying_persons=False), "1000.00")

    def test_student_all_year_floor_250_per_month(self):
        # 12 months x 250 floor = 3,000 when no earnings
        self.assertEqual(l5(monthly_flags=[True] * 12, monthly_actual=ZERO,
                            two_or_more_qualifying_persons=False), "3000.00")

    def test_two_or_more_persons_floor_500(self):
        self.assertEqual(l5(monthly_flags=[True] * 12, monthly_actual=ZERO,
                            two_or_more_qualifying_persons=True), "6000.00")

    def test_higher_of_floor_or_actual_when_flagged_month_worked(self):
        # flagged month earned 400 -> max(250, 400) = 400; flagged month earned 100 -> 250
        flags = [True, True] + [False] * 10
        actual = ["400", "100"] + ["0"] * 10
        self.assertEqual(l5(monthly_flags=flags, monthly_actual=actual,
                            two_or_more_qualifying_persons=False), "650.00")

    def test_unflagged_months_use_actual_only(self):
        flags = [False] * 12
        actual = ["100"] * 12
        self.assertEqual(l5(monthly_flags=flags, monthly_actual=actual,
                            two_or_more_qualifying_persons=True), "1200.00")

    def test_refusals(self):
        with self.assertRaises(Form2441SpouseError):
            l5(monthly_flags=NONE[:11], monthly_actual=ZERO, two_or_more_qualifying_persons=False)
        with self.assertRaises(Form2441SpouseError):
            l5(monthly_flags=[1] * 12, monthly_actual=ZERO, two_or_more_qualifying_persons=False)
        with self.assertRaises(Form2441SpouseError):
            l5(monthly_flags=NONE, monthly_actual=["-1"] + ["0"] * 11, two_or_more_qualifying_persons=False)


if __name__ == "__main__":
    unittest.main()
