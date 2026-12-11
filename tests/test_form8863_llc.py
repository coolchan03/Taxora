"""Form 8863 (2025) Lifetime Learning Credit, Part II lines 10-19.

OpenTaxSolver 2025 has no Form 8863 or education-credit routine in the extracted mswin package
(its tax_form_files and src lists have none), so there is no OpenTaxSolver cross-check for this
module. Expected values below are worked by hand from the printed lines of f8863--2025.pdf.
"""
import unittest

from taxora.form8863_llc import Form8863LLCError, lifetime_learning as llc


class LifetimeLearningCredit(unittest.TestCase):
    def test_full_credit_below_phaseout(self):
        # 8000 -> line 11 8000, line 12 1600.00; line 15 30000 >= 10000 so line 17 1.000
        r = llc(filing_status="single", magi="60000", expenses="8000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["12"], r["15"], r["17"], r["18"], r["19"]),
                         ("1600.00", "30000.00", "1.000", "1600.00", "1600.00"))

    def test_expenses_capped_at_10000(self):
        r = llc(filing_status="single", magi="60000", expenses="25000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["10"], r["11"], r["12"], r["18"]), ("25000.00", "10000.00", "2000.00", "2000.00"))

    def test_phaseout_ratio_half(self):
        # single 85000: line 15 = 5000, line 16 = 10000, line 17 = 0.500; 2000 * 0.5 = 1000
        r = llc(filing_status="single", magi="85000", expenses="10000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["17"], r["18"]), ("0.500", "1000.00"))

    def test_phaseout_ratio_rounds_to_three_places(self):
        # line 15 = 3333, line 17 = 0.333 (3333 / 10000); 1600 * 0.333 = 532.80
        r = llc(filing_status="single", magi="86667", expenses="8000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["17"], r["18"]), ("0.333", "532.80"))

    def test_joint_thresholds(self):
        # MFJ 170000: line 15 = 10000, line 16 = 20000, line 17 = 0.500; 10000 cap -> line 12 2000; 18 = 1000
        r = llc(filing_status="mfj", magi="170000", expenses="12000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["13"], r["16"], r["17"], r["18"]), ("180000.00", "20000.00", "0.500", "1000.00"))

    def test_at_or_above_threshold_gives_no_credit(self):
        r = llc(filing_status="single", magi="90000", expenses="8000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["15"], r["17"], r["18"], r["19"]), ("0.00", "0.000", "0.00", "0.00"))

    def test_nonrefundable_limited_by_tax_left(self):
        r = llc(filing_status="single", magi="60000", expenses="8000", form1040_line18="300", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")
        self.assertEqual((r["18"], r["19"]), ("1600.00", "300.00"))

    def test_mfs_refused(self):
        with self.assertRaises(Form8863LLCError):
            llc(filing_status="mfs", magi="60000", expenses="8000", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")

    def test_combined_american_opportunity_refused(self):
        with self.assertRaises(Form8863LLCError):
            llc(filing_status="single", magi="60000", expenses="8000",
                form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0", american_opportunity_line9="100.00")

    def test_negative_expenses_refused(self):
        with self.assertRaises(Form8863LLCError):
            llc(filing_status="single", magi="60000", expenses="-1.00", form1040_line18="5000", schedule3_1="0", schedule3_2="0", schedule3_6d="0", schedule3_6l="0")


if __name__ == "__main__":
    unittest.main()
