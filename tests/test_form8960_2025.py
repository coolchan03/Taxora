"""Form 8960 (2025) rough draft: hand arithmetic from the printed Part I and Part III lines."""
import unittest

from taxora.form8960_2025 import Form8960Error, net_investment_income as n


class Form8960Draft(unittest.TestCase):
    def test_nii_above_threshold(self):
        # interest 5,000 + dividends 10,000 + gain 5,000 = 20,000 (line 8); deductions 0; NII 20,000
        # MAGI 230,000 single -> line 15 30,000; line 16 min(20,000, 30,000) = 20,000; tax 760.00
        r = n(filing_status="single", line1="5000.00", line2="10000.00", line5d="5000.00", line13_magi="230000.00")
        self.assertEqual((r["8"], r["12"], r["15"], r["16"], r["17"]), ("20000.00", "20000.00", "30000.00", "20000.00", "760.00"))

    def test_qualifying_surviving_spouse_uses_250000(self):
        # Form 8960 instructions (i8960--2025.pdf): qualifying surviving spouse threshold is $250,000.
        r = n(filing_status="qss", line2="10000.00", line13_magi="240000.00")
        self.assertEqual((r["15"], r["17"]), ("0.00", "0.00"))

    def test_below_threshold_no_tax(self):
        r = n(filing_status="mfj", line2="10000.00", line13_magi="200000.00")
        self.assertEqual((r["15"], r["17"]), ("0.00", "0.00"))

    def test_deductions_reduce_nii(self):
        r = n(filing_status="single", line1="1000.00", line9d="400.00", line13_magi="250000.00")
        self.assertEqual((r["12"], r["17"]), ("600.00", "22.80"))

    def test_refusals(self):
        with self.assertRaises(Form8960Error):
            n(filing_status="single", entity="trust")
        with self.assertRaises(Form8960Error):
            n(filing_status="single", line9d="-5.00")


if __name__ == "__main__":
    unittest.main()
