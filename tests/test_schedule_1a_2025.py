"""Schedule 1-A (2025) rough draft: hand arithmetic from the printed lines of f1040s1a--2025.pdf."""
import unittest

from taxora.schedule_1a_2025 import Schedule1AError, deductions as d


class Schedule1ADraft(unittest.TestCase):
    def test_tips_and_overtime_below_threshold(self):
        # line 3 = 60,000; tips 4c 3,000 -> line 7 3,000 ; line 10 0 -> line 13 3,000
        # overtime 14c 1,500 -> line 15 1,500 ; line 18 0 -> line 21 1,500
        r = d(filing_status="single", line1_1040_11b="60000.00", line4c_tips="3000.00", line14c_overtime="1500.00")
        self.assertEqual((r["13"], r["21"], r["38"]), ("3000.00", "1500.00", "4500.00"))

    def test_tips_rounded_down_per_thousand_over_threshold(self):
        # line 3 = 151,500 -> line 10 1,500 -> line 11 = 1 (rounded down) -> line 12 100
        # line 7 = min(4,000, 25,000) = 4,000 -> line 13 = 3,900
        r = d(filing_status="single", line1_1040_11b="151500.00", line4c_tips="4000.00")
        self.assertEqual((r["11"], r["13"]), ("1", "3900.00"))

    def test_vehicle_interest_rounded_up(self):
        # line 23 = 5,000 -> line 24 5,000 ; line 3 = 100,500 -> line 27 500 -> line 28 = 1 (rounded up)
        # line 29 = 200 -> line 30 = 4,800
        r = d(filing_status="single", line1_1040_11b="100500.00", line23_vehicle_interest="5000.00")
        self.assertEqual((r["28"], r["30"]), ("1", "4800.00"))

    def test_senior_deduction_full_when_magi_low(self):
        r = d(filing_status="single", line1_1040_11b="60000.00", line31_senior_magi="60000.00",
              line36a_senior_eligible=True)
        self.assertEqual((r["35"], r["37"]), ("6000.00", "6000.00"))

    def test_senior_deduction_phaseout(self):
        # line 31 = 85,000 -> line 33 10,000 -> line 34 600 -> line 35 5,400
        r = d(filing_status="single", line1_1040_11b="85000.00", line31_senior_magi="85000.00",
              line36a_senior_eligible=True)
        self.assertEqual((r["35"], r["37"]), ("5400.00", "5400.00"))

    def test_refusals(self):
        with self.assertRaises(Schedule1AError):
            d(filing_status="xyz", line1_1040_11b="0")
        with self.assertRaises(Schedule1AError):
            d(filing_status="single", line1_1040_11b="-1")


if __name__ == "__main__":
    unittest.main()
