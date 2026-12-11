import unittest
from taxora.social_security_taxable import taxable_benefits, SocialSecurityError

class SocialSecurityTaxableTests(unittest.TestCase):
    def test_below_base_amount_none_taxable(self):
        self.assertEqual(taxable_benefits("10000.00","single","5000.00"),"0.00")

    def test_single_worksheet_1_hand_trace(self):
        # Line 6=35000, line 8=35000, line 10=10000, line 12=1000, line 13=9000,
        # line 14=4500, line 15=4500 (benefits half 5000), line 16=850, line 17=5350,
        # line 18=8500, line 19=5350.
        self.assertEqual(taxable_benefits("10000.00","single","30000.00"),"5350.00")

    def test_mfj_worksheet_1_hand_trace(self):
        # Line 8=35000, line 9=32000, line 10=3000, line 11=12000, line 13=3000,
        # line 14=1500, line 15=1500, line 16=0, line 17=1500, line 19=1500.
        self.assertEqual(taxable_benefits("10000.00","mfj","30000.00"),"1500.00")

    def test_eighty_five_percent_cap(self):
        self.assertEqual(taxable_benefits("10000.00","single","500000.00"),"8500.00")

    def test_mfs_living_with_spouse_refused(self):
        with self.assertRaises(SocialSecurityError):
            taxable_benefits("10000.00","mfs","30000.00")

    def test_negative_or_bad_input_refused(self):
        with self.assertRaises(SocialSecurityError):
            taxable_benefits("-1.00","single","0.00")

if __name__=="__main__":
    unittest.main()


class MfsLivedWithSpouse(unittest.TestCase):
    # Item 24 draft. Source: p915--2025.pdf Worksheet 1 note under line 9 and lines 17-19.
    def test_hand_trace_capped_at_85_percent_of_benefits(self):
        # line 6 = 5,000 + 30,000 = 35,000; line 8 = 35,000; line 17 = 29,750; line 18 = 8,500; line 19 = 8,500
        from taxora.social_security_taxable import taxable_benefits_mfs_lived_with
        self.assertEqual(taxable_benefits_mfs_lived_with("10000.00", "30000.00"), "8500.00")

    def test_hand_trace_below_cap(self):
        # line 6 = 5,000 + 1,000 = 6,000; line 17 = 5,100; line 18 = 8,500; line 19 = 5,100
        from taxora.social_security_taxable import taxable_benefits_mfs_lived_with
        self.assertEqual(taxable_benefits_mfs_lived_with("10000.00", "1000.00"), "5100.00")

    def test_no_taxable_when_schedule1_offsets(self):
        from taxora.social_security_taxable import taxable_benefits_mfs_lived_with
        self.assertEqual(taxable_benefits_mfs_lived_with("10000.00", "1000.00", schedule1_adjustments="9000.00"), "0.00")
