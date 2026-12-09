import unittest
from taxora.diagnostics import DiagnosticError
from taxora.niit_8960 import net_investment_income_tax, review_record, NiitError

class Form8960Tests(unittest.TestCase):
    def test_review_record_returns_line17(self):
        self.assertEqual(review_record({"nii": "100000.00", "magi": "300000.00", "status": "single"})["line17"], "3800.00")

    def test_review_record_returns_form_line_candidates(self):
        result=review_record({"nii":"50000.00","magi":"230000.00","status":"single"})
        self.assertEqual(result["line_candidates"],{
            "12":"50000.00","13":"230000.00","14":"200000.00",
            "15":"30000.00","16":"30000.00","17":"1140.00"})
        self.assertEqual(result["source_hashes"],{
            "form":"9b323b7166b5845a776f781b8c82eef94ccd998354e88fc33a1051c3b3789731",
            "instructions":"b10fbb23ff4a053db197285497a00914c558e3ae0cdf5c956b7c0c7867376428"})

    def test_qualifying_surviving_spouse_uses_joint_threshold(self):
        self.assertEqual(net_investment_income_tax("50000.00","260000.00","qss"),"380.00")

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

    def test_unknown_status_refused(self):
        with self.assertRaises(DiagnosticError):
            net_investment_income_tax("1.00","1.00","unsupported")

    def test_negative_nii_refused(self):
        with self.assertRaises(DiagnosticError):
            net_investment_income_tax("-1.00","1.00","single")

if __name__=="__main__":
    unittest.main()
