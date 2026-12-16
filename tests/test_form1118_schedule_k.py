"""Schedule K vintages follow the 2018 IRS schedule and instructions still used for 2025."""
import unittest

from taxora.form1118_schedule_k import compute
from tests.test_form1118 import empty_schedule_k


class Form1118ScheduleKTests(unittest.TestCase):
    def test_oldest_vintages_are_used_first_against_excess_limitation(self):
        data = empty_schedule_k()
        for year, value in ((2015, "25"), (2016, "50"), (2017, "60")):
            data["opening_vintages"][year - 2015]["amount"] = value
        result = compute(data, current_year_foreign_taxes="100", line11_limitation="200")
        self.assertEqual(result["line4"][2015], -25)
        self.assertEqual(result["line4"][2016], -50)
        self.assertEqual(result["line4"][2017], -25)
        self.assertEqual(result["line4_total"], -100)
        self.assertEqual(result["line8"][2015], 0)
        self.assertEqual(result["line8"][2016], 0)
        self.assertEqual(result["line8"][2017], 35)
        self.assertEqual(result["schedule_b_line5"], 100)
        self.assertEqual(result["line8_total"], 35)

    def test_tenth_preceding_vintage_expires_only_after_utilization(self):
        data = empty_schedule_k()
        data["opening_vintages"][0]["amount"] = "90"
        result = compute(data, current_year_foreign_taxes="0", line11_limitation="0")
        self.assertEqual(result["line4"][2015], 0)
        self.assertEqual(result["line5_expired"], 90)
        self.assertEqual(result["line5_total"], -90)
        self.assertEqual(result["line8_total"], 0)

    def test_current_excess_tax_carryback_and_remaining_carryforward_reconcile(self):
        data = empty_schedule_k()
        data["carryback_to_prior_year"] = dict(amount="25", prior_year_excess_limitation="40",
                                               source_id="prior-year-b-workpaper", reviewed=True)
        result = compute(data, current_year_foreign_taxes="150", line11_limitation="100")
        self.assertEqual(result["line6_total"], 50)
        self.assertEqual(result["line7_total"], -25)
        self.assertEqual(result["line8"][2025], 25)
        self.assertEqual(result["line8_total"], 25)

    def test_refuses_unreviewed_or_malformed_vintage_and_overlarge_carryback(self):
        data = empty_schedule_k()
        data["opening_vintages"][4]["reviewed"] = False
        with self.assertRaisesRegex(ValueError, "opening vintage rows"):
            compute(data, current_year_foreign_taxes="0", line11_limitation="0")
        data = empty_schedule_k()
        data["carryback_to_prior_year"] = dict(amount="51", prior_year_excess_limitation="50",
                                               source_id="prior-year-b-workpaper", reviewed=True)
        with self.assertRaisesRegex(ValueError, "cannot exceed"):
            compute(data, current_year_foreign_taxes="150", line11_limitation="100")


if __name__ == "__main__":
    unittest.main()
