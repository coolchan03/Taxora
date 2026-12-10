"""Tenth synthetic sample: Mississippi resident individual return, 2025 (Form 80-105).

Hand arithmetic from the printed 2025 Form 80-105 and the 2025 Individual Income Tax Instructions
(both downloaded from the MS DOR into references/state-local/US-MS/2025). OpenTaxSolver 2025 has no
Mississippi routine (its state list is AZ, CA, MA, MI, NC, NJ, NY, OH, OR, PA, VA), so these values
are not OpenTaxSolver cross-checks. Synthetic values only.

Sample: single taxpayer, MS AGI 50,000 (federal AGI with no MS modifications), one dependent
(line 7), standard deduction 2,300 (single), no withholding in the first test.
"""
import unittest

from taxora.state_ms_80105_2025 import MS80105Error, resident_return as ms


class MississippiResident2025(unittest.TestCase):
    def test_tenth_sample_single_one_dependent(self):
        r = ms(filing_status="single", ms_agi="50000", dependents=1)
        # line 10 1,500; line 11 6,000; line 12 7,500; line 14 2,300; line 16 40,200;
        # line 17 = (40,200 - 10,000) x 4.4% = 1,328.80
        self.assertEqual((r["10"], r["12"], r["14"], r["16"]), ("1500.00", "7500.00", "2300.00", "40200.00"))
        self.assertEqual((r["17"], r["23"], r["35"], r["29"]), ("1328.80", "1328.80", "1328.80", "0.00"))
        self.assertEqual(r["refund_or_balance"], "owed")

    def test_head_of_family_with_age_box(self):
        # line 9 = 1 dependent + 1 box = 2; line 10 3,000; line 11 HOH 8,000; line 12 11,000
        # taxable 30,000 - 3,400 - 11,000 = 15,600; tax 5,600 x 4.4% = 246.40
        r = ms(filing_status="hoh", ms_agi="30000", dependents=1, age_blind_boxes=1)
        self.assertEqual((r["9"], r["10"], r["12"], r["14"]), ("2.00", "3000.00", "11000.00", "3400.00"))
        self.assertEqual(r["17"], "246.40")

    def test_joint_two_dependents(self):
        # line 10 3,000; line 11 12,000; line 12 15,000; standard 4,600; taxable 70,400
        # tax 60,400 x 4.4% = 2,657.60
        r = ms(filing_status="mfj", ms_agi="90000", dependents=2)
        self.assertEqual((r["12"], r["14"], r["17"]), ("15000.00", "4600.00", "2657.60"))

    def test_zero_tax_inside_first_10000(self):
        r = ms(filing_status="single", ms_agi="12000", dependents=0)
        # taxable 12,000 - 2,300 - 6,000 = 3,700 -> 0% band
        self.assertEqual((r["16"], r["17"], r["23"]), ("3700.00", "0.00", "0.00"))

    def test_itemized_greater_than_standard_used(self):
        r = ms(filing_status="single", ms_agi="50000", dependents=0, itemized="9000.00")
        self.assertEqual(r["14"], "9000.00")
        # taxable 50,000 - 9,000 - 6,000 = 35,000; tax 25,000 x 4.4% = 1,100.00
        self.assertEqual(r["17"], "1100.00")

    def test_withholding_gives_refund(self):
        r = ms(filing_status="single", ms_agi="50000", dependents=1, withheld="1500.00")
        self.assertEqual((r["28"], r["29"], r["35"], r["refund_or_balance"]), ("1500.00", "171.20", "0.00", "refund"))

    def test_refusals(self):
        with self.assertRaises(MS80105Error):
            ms(filing_status="mfs", ms_agi="50000")
        with self.assertRaises(MS80105Error):
            ms(filing_status="single", ms_agi="50000", ms_modifications={"ss_exclusion": "1"})
        with self.assertRaises(MS80105Error):
            ms(filing_status="single", ms_agi="-1")
        with self.assertRaises(MS80105Error):
            ms(filing_status="single", ms_agi="50000", dependents=-1)


if __name__ == "__main__":
    unittest.main()
