"""Form 8959 (2025) rough draft: hand arithmetic from the printed thresholds and rates."""
import unittest

from taxora.form8959_2025 import Form8959Error, additional_medicare as a


class Form8959Draft(unittest.TestCase):
    def test_wage_over_threshold(self):
        # wages 250,000 single: line 6 50,000 -> line 7 450.00
        r = a(filing_status="single", line1_w2_box5="250000.00", line19_medicare_withheld="3625.00")
        self.assertEqual((r["6"], r["7"], r["18"]), ("50000.00", "450.00", "450.00"))
        # line 21 = 250,000 x 1.45% = 3,625.00; line 22 = 0; line 24 = 0
        self.assertEqual((r["21"], r["22"], r["24"]), ("3625.00", "0.00", "0.00"))

    def test_joint_threshold_and_se_income(self):
        # joint, wages 240,000, SE 20,000: line 6 0 (240k < 250k); line 11 = 10,000; line 12 = 10,000; line 13 = 90.00
        r = a(filing_status="mfj", line1_w2_box5="240000.00", line8_se_income="20000.00")
        self.assertEqual((r["7"], r["13"], r["18"]), ("0.00", "90.00", "90.00"))

    def test_withholding_excess_counts_as_credit(self):
        # wages 100,000 single: regular Medicare 1,450; withheld 1,500 -> line 22 50.00
        r = a(filing_status="single", line1_w2_box5="100000.00", line19_medicare_withheld="1500.00")
        self.assertEqual((r["22"], r["24"]), ("50.00", "50.00"))

    def test_refusals(self):
        with self.assertRaises(Form8959Error):
            a(filing_status="xyz")
        with self.assertRaises(Form8959Error):
            a(filing_status="single", line1_w2_box5="-1")


if __name__ == "__main__":
    unittest.main()
