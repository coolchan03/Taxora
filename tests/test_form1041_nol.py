"""Form 172 Part I (2025) for estates and trusts, hand-checked against the form lines.

Sources: references/federal/irs/2025/f172--2025.pdf Part I; i172--2025.pdf lines 1, 3, 9,
10, 17, 19-22, 23 and 24 rules.
"""
import unittest
from decimal import Decimal as D

from taxora.form1041_nol import form172_part1_estate_trust as nol


class Form172EstateTrustPart1Tests(unittest.TestCase):
    def test_nonbusiness_deduction_excess_is_added_back(self):
        # Line 1: -10,000 + 600 exemption = -9,400. Line 9: 2,000 - 500 = 1,500 added back.
        # Line 24: -9,400 + 1,500 = -7,900 -> NOL 7,900.
        r = nol(taxable_income="-10000", exemption="600",
                nonbusiness_deductions="2000", nonbusiness_income="500")
        self.assertEqual((r["1"], r["9"], r["24"], r["nol"]),
                         (D("-9400"), D("1500"), D("-7900"), D("7900")))

    def test_capital_loss_limited_to_3000_with_carryover_added_back(self):
        # Lines 2/3: 5,500 - 1,000 = line 4 of 4,500. Line 16 Schedule D loss 5,500:
        # line 18 5,500, line 19 3,000 (limit), line 20 2,500, line 21 0.
        # Line 22: 4,500 - 2,500 = 2,000 added back. Line 1: -20,000 + 600 = -19,400.
        # Line 24: -19,400 + 2,000 = -17,400.
        r = nol(taxable_income="-20000", exemption="600",
                nonbusiness_capital_losses="5500", nonbusiness_capital_gains="1000",
                schedule_d_net_loss="5500")
        self.assertEqual((r["4"], r["15"], r["18"], r["19"], r["20"], r["21"], r["22"]),
                         (D("4500"), D("4500"), D("5500"), D("3000"), D("2500"), D("0"), D("2000")))
        self.assertEqual((r["24"], r["nol"]), (D("-17400"), D("17400")))

    def test_section_1202_exclusion_added_back(self):
        # Line 1: -5,000 + 600 = -4,400. Line 17 1,000 added back: -3,400.
        r = nol(taxable_income="-5000", exemption="600", section_1202_exclusion="1000")
        self.assertEqual((r["24"], r["nol"]), (D("-3400"), D("3400")))

    def test_line_10_capped_at_line_5(self):
        # Line 3 3,000 -> line 5 3,000; line 7 0; line 8 3,000; line 6 500:
        # line 9 0; line 10 = 2,500 (below line 5). Line 1 -10,000 -> NOL 10,000.
        r = nol(taxable_income="-10000", nonbusiness_capital_gains="3000",
                nonbusiness_deductions="500")
        self.assertEqual((r["5"], r["8"], r["9"], r["10"]),
                         (D("3000"), D("3000"), D("0"), D("2500")))
        self.assertEqual(r["nol"], D("10000"))

    def test_other_year_nol_is_added_back(self):
        # Line 1 -9,400; line 23 1,000 added back: -8,400.
        r = nol(taxable_income="-10000", exemption="600", nol_from_other_years="1000")
        self.assertEqual((r["23"], r["24"], r["nol"]), (D("1000"), D("-8400"), D("8400")))

    def test_income_year_has_no_nol(self):
        r = nol(taxable_income="10000", exemption="600")
        self.assertEqual((r["1"], r["24"], r["nol"]), (D("10600"), D("10600"), D("0")))

    def test_charitable_and_distribution_deductions_are_added_to_line_1(self):
        # Taxable income -2,000 + charitable 3,000 + IDD 4,000 + exemption 600 = 5,600 (no NOL).
        r = nol(taxable_income="-2000", charitable_deduction="3000",
                income_distribution_deduction="4000", exemption="600")
        self.assertEqual((r["1"], r["nol"]), (D("5600"), D("0")))

    def test_negative_positive_line_is_refused(self):
        with self.assertRaises(ValueError):
            nol(taxable_income="0", nonbusiness_deductions="-1")


if __name__ == "__main__":
    unittest.main()
