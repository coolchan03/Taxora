"""Schedule R (2025) rough draft: hand arithmetic from the printed lines of f1040sr--2025.pdf."""
import unittest

from taxora.schedule_r_2025 import ScheduleRError, credit_elderly as r


class ScheduleRDraft(unittest.TestCase):
    def test_single_credit_limited_by_tax_limit(self):
        # base 5,000 (line 12); AGI 20,000 -> line 16 15,000 -> line 17 7,500 -> line 18 7,500
        # line 19 = 5,000 - 7,500 -> 0 (no credit)
        out = r(filing_status="single", line12_base="5000.00", line14_agi="20000.00", line21_tax_limit="500.00")
        self.assertEqual((out["16"], out["17"], out["19"], out["22"]), ("15000.00", "7500.00", "0.00", "0.00"))

    def test_credit_at_fifteen_percent(self):
        # base 5,000, AGI 6,000 -> line 16 1,000 -> line 17 500 -> line 19 4,500 -> line 20 675.00
        out = r(filing_status="single", line12_base="5000.00", line14_agi="6000.00", line21_tax_limit="900.00")
        self.assertEqual((out["17"], out["19"], out["20"], out["22"]), ("500.00", "4500.00", "675.00", "675.00"))

    def test_tax_limit_caps_credit(self):
        out = r(filing_status="single", line12_base="5000.00", line14_agi="6000.00", line21_tax_limit="100.00")
        self.assertEqual(out["22"], "100.00")

    def test_joint_base_by_qualification(self):
        out = r(filing_status="mfj", line12_base="7500.00", line14_agi="10000.00", line21_tax_limit="9999.00")
        self.assertEqual(out["15"], "7500.00")
        out2 = r(filing_status="mfj", line12_base="10000.00", line14_agi="10000.00", line21_tax_limit="9999.00",
                 mfj_both_qualify=True)
        self.assertEqual(out2["15"], "10000.00")

    def test_refusals(self):
        with self.assertRaises(ScheduleRError):
            r(filing_status="xyz", line12_base="0", line14_agi="0", line21_tax_limit="0")
        with self.assertRaises(ScheduleRError):
            r(filing_status="single", line12_base="-1", line14_agi="0", line21_tax_limit="0")


if __name__ == "__main__":
    unittest.main()
