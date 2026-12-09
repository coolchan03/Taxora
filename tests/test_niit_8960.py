import unittest
from taxora.diagnostics import DiagnosticError
from taxora.niit_8960 import net_investment_income_tax, review_record, NiitError

class Form8960Tests(unittest.TestCase):
    def test_review_record_returns_line17(self):
        self.assertEqual(review_record({"nii": "100000.00", "magi": "300000.00", "status": "single"})["line17"], "3800.00")

    def test_review_record_requires_exact_fields(self):
        with self.assertRaises(NiitError):
            review_record({"nii": "1.00"})

    def test_single_magi_over_threshold_limited_by_nii(self):
        # line 15 = 230000-200000 = 30000; line 16 = min(50000, 30000); tax 3.8% = 1140.00
        self.assertEqual(net_investment_income_tax("50000.00","230000.00","single"),"1140.00")

    def test_nii_limits_when_smaller(self):
        # line 15 = 210000-200000 = 10000; line 16 = min(10000, 10000) = 10000; tax 380.00
        self.assertEqual(net_investment_income_tax("10000.00","210000.00","hoh"),"380.00")

    def test_below_threshold_no_tax(self):
        self.assertEqual(net_investment_income_tax("50000.00","150000.00","single"),"0.00")

    def test_mfj_threshold_is_250000(self):
        self.assertEqual(net_investment_income_tax("50000.00","260000.00","mfj"),"380.00")

    def test_mfs_threshold_is_125000(self):
        self.assertEqual(net_investment_income_tax("50000.00","130000.00","mfs"),"190.00")

    def test_unsupported_status_refused(self):
        with self.assertRaises(DiagnosticError):
            net_investment_income_tax("1.00","1.00","qss")

    def test_negative_nii_refused(self):
        with self.assertRaises(DiagnosticError):
            net_investment_income_tax("-1.00","1.00","single")

if __name__=="__main__":
    unittest.main()
