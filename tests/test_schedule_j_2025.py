"""Schedule J (2025) rough draft: line arithmetic only; prior-year tax values are caller-supplied."""
import unittest

from taxora.schedule_j_2025 import ScheduleJError, farm_averaging as j


class ScheduleJDraft(unittest.TestCase):
    def test_one_third_of_elected_farm_income(self):
        # line 2a 9,000 -> line 6 = 3,000.00; line 3 = 40,000 - 9,000 = 31,000
        r = j(line1="40000.00", line2a="9000.00", line4_tax_on_line3="4000.00")
        self.assertEqual((r["3"], r["6"], r["10"]), ("31000.00", "3000.00", "3000.00"))

    def test_sum_of_prior_year_taxes_to_form1040(self):
        r = j(line1="40000.00", line2a="9000.00", line4_tax_on_line3="4000.00", line8_tax_2022="300.00",
              line12_tax_2023="250.00", line16_tax_2024="200.00")
        # line 17 = 4000 + 300 + 250 + 200 = 4750
        self.assertEqual((r["17"], r["23"]), ("4750.00", "4750.00"))

    def test_other_adjustments_subtract(self):
        r = j(line1="10000.00", line4_tax_on_line3="1000.00", line19="100.00", line20="50.00")
        self.assertEqual((r["22"], r["23"]), ("150.00", "850.00"))

    def test_refusals(self):
        with self.assertRaises(ScheduleJError):
            j(line1="1000.00", line2a="2000.00", line4_tax_on_line3="0")
        with self.assertRaises(ScheduleJError):
            j(line1="-1", line4_tax_on_line3="0")


if __name__ == "__main__":
    unittest.main()
