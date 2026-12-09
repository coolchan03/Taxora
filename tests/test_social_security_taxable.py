import unittest
from taxora.social_security_taxable import taxable_benefits, review_record, SocialSecurityError

class SocialSecurityTaxableTests(unittest.TestCase):
    def test_review_record_returns_line6b(self):
        self.assertEqual(review_record({"benefits": "10000.00", "status": "single",
                                        "other_income": "30000.00", "adjustments": "0.00",
                                        "schedule1_adjustments": "0.00"})["line6b"], "5350.00")

    def test_review_record_requires_complete_inputs(self):
        with self.assertRaises(SocialSecurityError):
            review_record({"benefits": "1.00"})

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
        with self.assertRaises(SocialSecurityError) as ctx:
            taxable_benefits("10000.00","mfs","30000.00")
        self.assertEqual(ctx.exception.diagnostic.form, "Form 1040")
        self.assertEqual(ctx.exception.diagnostic.line, "6b")

    def test_negative_or_bad_input_refused(self):
        with self.assertRaises(SocialSecurityError):
            taxable_benefits("-1.00","single","0.00")

if __name__=="__main__":
    unittest.main()
