import unittest
from taxora.niit_8960 import net_investment_income_tax, NiitError

class Form8960Tests(unittest.TestCase):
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

    def test_qss_threshold_is_250000(self):
        # i8960 2025 Line 14 table: qualifying surviving spouse $250,000.
        self.assertEqual(net_investment_income_tax("50000.00","260000.00","qss"),"380.00")

    def test_unsupported_status_refused(self):
        with self.assertRaises(NiitError):
            net_investment_income_tax("1.00","1.00","widow")

    def test_full_form_lines_1_to_17(self):
        from taxora.niit_8960 import form8960
        r = form8960("single", **{"1": "4000", "2": "6000", "4a": "12000", "4b": "-2000",
                     "5a": "30000", "5b": "-5000", "9a": "1000", "9b": "1500",
                     "agi": "205000", "form2555_42": "20000", "form2555_44": "3000"})
        l = r["lines"]
        # 8 = 4,000 + 6,000 + 10,000 + 25,000 = 45,000; 11 = 2,500; 12 = 42,500.
        self.assertEqual((l["4c"], l["5d"], l["8"], l["9d"], l["11"], l["12"]),
                         ("10000.00", "25000.00", "45000.00", "2500.00", "2500.00", "42500.00"))
        # MAGI 205,000 + 17,000 = 222,000; 15 = 22,000; 16 = 22,000; tax 836.00.
        self.assertEqual((l["13"], l["15"], l["16"], l["17"]),
                         ("222000.00", "22000.00", "22000.00", "836.00"))
        self.assertEqual(r["line_candidates"], {"schedule2.12": "836.00"})

    def test_full_form_net_loss_floors_line_12(self):
        from taxora.niit_8960 import form8960
        l = form8960("mfj", **{"5a": "-3000", "9a": "500", "agi": "400000"})["lines"]
        self.assertEqual((l["8"], l["12"], l["17"]), ("-3000.00", "0.00", "0.00"))
        with self.assertRaises(NiitError):
            form8960("mfj", **{"1": "-1"})
        with self.assertRaises(NiitError):
            form8960("mfj", **{"form2555_42": "1", "form2555_44": "2"})

    def test_negative_nii_refused(self):
        with self.assertRaises(NiitError):
            net_investment_income_tax("-1.00","1.00","single")

if __name__=="__main__":
    unittest.main()
