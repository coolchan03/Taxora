"""Schedule A for 2018-2023, hand-checked against each year's f1040sa and i1040sca PDFs."""
import unittest
from decimal import Decimal as D

from taxora.prior_years import engine as e


class ScheduleA(unittest.TestCase):
    def test_lines_2023(self):
        # AGI 150,000: 3 = 150,000 x 7.5% = 11,250; 4 = 15,000 - 11,250 = 3,750.
        # 5d = 9,000 + 4,000 + 500 = 13,500, 5e limited to 10,000; 7 = 10,000 + 200.
        # 8e = 12,000 + 300 + 100; 10 = 12,400 + 1,000; 14 = 3,000 + 500 + 0.
        # 17 = 3,750 + 10,200 + 13,400 + 3,500 + 0 + 50 = 30,900.
        r = e.schedule_a(2023, "single", "150000", {"1": "15000", "5a": "9000", "5b": "4000", "5c": "500",
                                                    "6": "200", "8a": "12000", "8b": "300", "8c": "100",
                                                    "9": "1000", "11": "3000", "12": "500", "16": "50"})
        self.assertEqual([r[k] for k in ("3", "4", "5d", "5e", "7", "8d", "8e", "10", "14", "17")],
                         [D("11250.00"), D("3750.00"), D("13500.00"), D("10000.00"), D("10200.00"), D("0.00"),
                          D("12400.00"), D("13400.00"), D("3500.00"), D("30900.00")])
        self.assertNotIn("mortgage_insurance_worksheet", r)

    def test_married_filing_separately_tax_limit(self):
        self.assertEqual(e.schedule_a(2022, "mfs", "80000", {"5a": "7000"})["5e"], D("5000.00"))
        self.assertEqual(e.schedule_a(2018, "mfj", "80000", {"5a": "7000"})["5e"], D("7000.00"))

    def test_mortgage_insurance_worksheet(self):
        # 2021, single, AGI 104,250: over by 4,250, up to 5,000; 5,000 / 10,000 = 0.5;
        # 1,200 x 0.5 = 600; deduction 1,200 - 600 = 600.
        w = e.schedule_a(2021, "single", "104250", mortgage_insurance_premiums="1200")
        self.assertEqual((w["8d"], w["mortgage_insurance_worksheet"]["4"], w["mortgage_insurance_worksheet"]["5"]),
                         (D("600.00"), D("5000"), D("0.5")))
        # 2018, MFS, AGI 51,200: over by 1,200, up to 1,500; 1,500 / 5,000 = 0.3; 800 x 0.3 = 240; 560.
        self.assertEqual(e.schedule_a(2018, "mfs", "51200", mortgage_insurance_premiums="800")["8d"], D("560.00"))
        # Not over the threshold: the whole amount; far over it: nothing.
        self.assertEqual(e.schedule_a(2019, "mfj", "100000", mortgage_insurance_premiums="900")["8d"], D("900.00"))
        self.assertEqual(e.schedule_a(2020, "hoh", "109001", mortgage_insurance_premiums="900")["8d"], D("0.00"))
        with self.assertRaisesRegex(e.PriorYearError, "reserved"):
            e.schedule_a(2022, "single", "50000", mortgage_insurance_premiums="100")

    def test_refusals(self):
        with self.assertRaisesRegex(e.PriorYearError, "20% of AGI"):
            e.schedule_a(2023, "single", "50000", {"11": "10001"})
        self.assertEqual(e.schedule_a(2023, "single", "50000", {"11": "10001"}, gift_limits_reviewed=True)["14"],
                         D("10001.00"))
        with self.assertRaisesRegex(e.PriorYearError, "not an entry line"):
            e.schedule_a(2023, "single", "50000", {"17": "1"})
        with self.assertRaisesRegex(e.PriorYearError, "not built"):
            e.schedule_a(2017, "single", "50000")

    def test_into_form_1040(self):
        # 2023 single, wages 150,000 (AGI line 11). Schedule A as in test_lines_2023: 30,900 on line 12.
        entered = {"1": "15000", "5a": "9000", "5b": "4000", "5c": "500", "6": "200", "8a": "12000", "8b": "300",
                   "8c": "100", "9": "1000", "11": "3000", "12": "500", "16": "50"}
        sa = e.schedule_a(2023, "single", "150000", entered)
        r = e.form1040(2023, "single", lines={"1a": "150000"}, schedule_a_result=sa)
        self.assertEqual((r["lines"]["11"], r["lines"]["12"], r["lines"]["15"]),
                         (D("150000.00"), D("30900.00"), D("119100.00")))
        # 2021 sends line 17 to line 12a.
        sa21 = e.schedule_a(2021, "mfj", "90000", {"5a": "26000", "8a": "20000"})
        self.assertEqual(e.form1040(2021, "mfj", lines={"1": "90000"}, schedule_a_result=sa21)["lines"]["12a"],
                         D("30000.00"))
        with self.assertRaisesRegex(e.PriorYearError, "line 2 must equal"):
            e.form1040(2023, "single", lines={"1a": "149000"}, schedule_a_result=sa)
        with self.assertRaisesRegex(e.PriorYearError, "another year"):
            e.form1040(2022, "single", lines={"1a": "150000"}, schedule_a_result=sa)
        small = e.schedule_a(2023, "single", "150000", {"5a": "5000"})
        with self.assertRaisesRegex(e.PriorYearError, "less than the standard"):
            e.form1040(2023, "single", lines={"1a": "150000"}, schedule_a_result=small)
        elected = e.schedule_a(2023, "single", "150000", {"5a": "5000"}, elect_to_itemize=True)
        self.assertEqual(e.form1040(2023, "single", lines={"1a": "150000"}, schedule_a_result=elected)["lines"]["12"],
                         D("5000.00"))
        with self.assertRaisesRegex(e.PriorYearError, "not both"):
            e.form1040(2023, "single", lines={"1a": "150000"}, schedule_a_result=sa, itemized_deductions="1")


if __name__ == "__main__":
    unittest.main()
