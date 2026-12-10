"""Form 2441 (2025) Part III lines 12-31, checked against hand arithmetic from the printed lines.

Expected values are worked by hand from the printed line instructions in f2441--2025.pdf
(page 2), not copied from the code. Synthetic inputs only.
"""
import unittest

from taxora.form2441_part3 import Form2441Part3Error, part3


class Form2441Part3Tests(unittest.TestCase):
    def test_no_benefits_two_persons_caps_line31_at_6000(self):
        r = part3(benefits_12="0", qualified_16="8000", earned_18="60000", qualifying_persons=2,
                  column_d_total_30="8000")
        self.assertEqual(r["15"], "0.00")
        self.assertEqual(r["17"], "0.00")
        self.assertEqual(r["20"], "0.00")
        self.assertEqual(r["27"], "6000.00")
        self.assertEqual(r["29"], "6000.00")
        self.assertEqual(r["31"], "6000.00")

    def test_benefits_reduce_credit_base_one_person(self):
        # Line 12 = 2000; line 16 = 5000; earned 50000; one person; line 22 "No" (zero).
        r = part3(benefits_12="2000", qualified_16="5000", earned_18="50000", qualifying_persons=1,
                  column_d_total_30="4000")
        self.assertEqual(r["15"], "2000.00")      # 12 + 13 - 14
        self.assertEqual(r["17"], "2000.00")      # smaller of 15 or 16
        self.assertEqual(r["20"], "2000.00")
        self.assertEqual(r["23"], "2000.00")      # 15 - 22
        self.assertEqual(r["24"], "0.00")         # smallest of 20, 21, 22 (22 is zero)
        self.assertEqual(r["25"], "2000.00")      # smaller of 20 or 21 (line 22 "No")
        self.assertEqual(r["26"], "0.00")         # 23 - 25, not below zero
        self.assertEqual(r["27"], "3000.00")
        self.assertEqual(r["28"], "2000.00")      # 24 + 25
        self.assertEqual(r["29"], "1000.00")      # 27 - 28
        self.assertEqual(r["31"], "1000.00")      # smaller of 29 or 30 (30 = 4000)

    def test_line22_yes_splits_deductible_and_excluded(self):
        r = part3(benefits_12="2000", qualified_16="5000", earned_18="50000", qualifying_persons=1,
                  sole_prop_flag_22=True, sole_prop_22="500", column_d_total_30="4000")
        self.assertEqual(r["23"], "1500.00")
        self.assertEqual(r["24"], "500.00")       # smallest of 20, 21, 22
        self.assertEqual(r["25"], "1500.00")      # (smaller of 20/21) minus 24
        self.assertEqual(r["26"], "0.00")
        self.assertEqual(r["28"], "2000.00")
        self.assertEqual(r["31"], "1000.00")

    def test_carryover_and_forfeited_combine_into_line15(self):
        r = part3(benefits_12="1000", carryover_13="500", forfeited_14="200", qualified_16="9000",
                  earned_18="40000", qualifying_persons=2, column_d_total_30="9000")
        self.assertEqual(r["15"], "1300.00")      # 1000 + 500 - 200
        self.assertEqual(r["17"], "1300.00")
        self.assertEqual(r["20"], "1300.00")

    def test_earned_income_limits_line20(self):
        r = part3(benefits_12="0", qualified_16="5000", earned_18="800", spouse_earned_19=None,
                  qualifying_persons=1, column_d_total_30="5000")
        self.assertEqual(r["20"], "0.00")         # 17 is zero here, so 20 is zero
        r2 = part3(benefits_12="6000", qualified_16="5000", earned_18="800", qualifying_persons=1,
                   column_d_total_30="5000")
        self.assertEqual(r2["17"], "5000.00")
        self.assertEqual(r2["20"], "800.00")      # smallest of 17, 18, 19 (19 uses 18 when not joint)

    def test_spouse_earned_income_joint_limit(self):
        r = part3(benefits_12="6000", qualified_16="5000", earned_18="50000", spouse_earned_19="300",
                  qualifying_persons=1, column_d_total_30="5000")
        self.assertEqual(r["19"], "300.00")
        self.assertEqual(r["20"], "300.00")

    def test_refusals(self):
        with self.assertRaises(Form2441Part3Error):
            part3(benefits_12="0", qualified_16="0", earned_18="0", qualifying_persons=1,
                  column_d_total_30="0", mfs=True)
        with self.assertRaises(Form2441Part3Error):
            part3(benefits_12="1", carryover_13="0", forfeited_14="2", qualified_16="0",
                  earned_18="0", qualifying_persons=1, column_d_total_30="0")
        with self.assertRaises(Form2441Part3Error):
            part3(benefits_12="-1", qualified_16="0", earned_18="0", qualifying_persons=1,
                  column_d_total_30="0")
        with self.assertRaises(Form2441Part3Error):
            part3(benefits_12="0", qualified_16="0", earned_18="0", qualifying_persons=0,
                  column_d_total_30="0")

    def test_mfs_unmarried_treatment_uses_line18(self):
        # Instructions, Married Persons Filing Separately: all four facts affirmed, line 19 = line 18
        r = part3(benefits_12="6000", qualified_16="5000", earned_18="800", qualifying_persons=1,
                   column_d_total_30="5000", mfs=True, mfs_unmarried_affirmed=(True, True, True, True))
        self.assertEqual((r["19"], r["20"]), ("800.00", "800.00"))

    def test_mfs_refused_without_all_facts(self):
        for facts in (None, (True, True, True), (True, True, True, False)):
            with self.subTest(facts=facts):
                with self.assertRaises(Form2441Part3Error):
                    part3(benefits_12="6000", qualified_16="5000", earned_18="800", qualifying_persons=1,
                          column_d_total_30="5000", mfs=True, mfs_unmarried_affirmed=facts)

    def test_mfs_refuses_spouse_earned_income(self):
        with self.assertRaises(Form2441Part3Error):
            part3(benefits_12="6000", qualified_16="5000", earned_18="800", spouse_earned_19="300",
                  qualifying_persons=1, column_d_total_30="5000", mfs=True,
                  mfs_unmarried_affirmed=(True, True, True, True))


if __name__ == "__main__":
    unittest.main()
