"""Schedule 1 (2025) rough draft: hand arithmetic from the printed line structure (f1040s1--2025.pdf)."""
import unittest

from taxora.schedule1_2025 import Schedule1Error, schedule1


class Schedule1Draft(unittest.TestCase):
    def test_additional_income_lines_1_to_10(self):
        r = schedule1(income={"1": "100.00", "2a": "200.00", "3": "3000.00", "7": "50.00", "8a": "400.00"})
        # line 9 = 8a 400; line 10 = 1 + 2a + 3 + 7 + 9 = 100 + 200 + 3000 + 50 + 400 = 3750
        self.assertEqual((r["9"], r["10"], r["form1040_line8"]), ("400.00", "3750.00", "3750.00"))

    def test_adjustments_lines_11_to_26(self):
        r = schedule1(adjustments={"11": "300.00", "15": "1000.00", "17": "2000.00", "19a": "500.00"},
                      other_adjustments={"24a": "100.00", "24z": "25.00"})
        # line 25 = 125; line 26 = 300 + 1000 + 2000 + 500 + 125 = 3925
        self.assertEqual((r["25"], r["26"], r["form1040_line10"]), ("125.00", "3925.00", "3925.00"))

    def test_zero_schedule(self):
        r = schedule1()
        self.assertEqual((r["10"], r["26"]), ("0.00", "0.00"))
        self.assertFalse(r["can_file"])

    def test_refusals(self):
        with self.assertRaises(Schedule1Error):
            schedule1(income={"4": "-5.00"})
        with self.assertRaises(Schedule1Error):
            schedule1(income={"99": "1.00"})
        with self.assertRaises(Schedule1Error):
            schedule1(adjustments={"24a": "1.00"})
        with self.assertRaises(Schedule1Error):
            schedule1(other_adjustments={"11": "1.00"})


if __name__ == "__main__":
    unittest.main()
