"""2026 Estimated Tax Worksheet (Form 1040-ES) lines 1-15 (taxora/estimated_tax_2026.py).

Source: the 2026 Form 1040-ES package (worksheet, 2026 Tax Rate Schedules, Line 12b
instructions). Synthetic figures, checked by hand.
"""
import unittest
from decimal import Decimal as D

from taxora.estimated_tax_2026 import estimated_tax_2026, tax_2026


class EstimatedTax2026(unittest.TestCase):
    def test_single_with_self_employment(self):
        # 120,000 - 16,100 = 103,900: 5,800 + 22% x 53,500 = 17,570; plus SE tax 5,000 = 22,570.
        # 90% = 20,313; 2025 tax 18,000 (AGI 140,000, so 100%); line 12c 18,000; withholding
        # 10,000: line 14a 8,000, 14b 12,570; line 15 = 2,000 a quarter.
        w = estimated_tax_2026(filing_status="single", expected_agi="120000", deductions="16100",
                               self_employment_tax="5000", prior_year_tax="18000",
                               prior_year_agi="140000", withholding="10000")
        self.assertEqual((w["3"], w["4"], w["11c"], w["12a"], w["12b"], w["12c"], w["14a"],
                          w["14b"], w["15"]),
                         (D("103900.00"), D("17570.00"), D("22570.00"), D("20313.00"),
                          D("18000.00"), D("18000.00"), D("8000.00"), D("12570.00"),
                          D("2000.00")))
        self.assertTrue(w["required"])

    def test_110_percent_rule_and_overpayment(self):
        # Joint: 250,000 - 32,200 = 217,800: 35,932 + 24% x 6,400 = 37,468; 90% = 33,721.20.
        # 2025 AGI 200,000 > 150,000: 110% of 30,000 = 33,000. Withholding 20,000: line 14a
        # 13,000; a quarter is 3,250, less a 250 overpayment applied = 3,000.
        w = estimated_tax_2026(filing_status="mfj", expected_agi="250000", deductions="32200",
                               prior_year_tax="30000", prior_year_agi="200000",
                               withholding="20000", overpayment_applied="250")
        self.assertEqual((w["4"], w["12a"], w["12b"], w["12c"], w["15"]),
                         (D("37468.00"), D("33721.20"), D("33000.00"), D("33000.00"),
                          D("3000.00")))
        self.assertTrue(w["12b_110_percent"])
        # Married filing separately uses the $75,000 line: 2025 AGI 80,000 triggers 110%.
        w = estimated_tax_2026(filing_status="mfs", expected_agi="90000", deductions="16100",
                               prior_year_tax="10000", prior_year_agi="80000")
        self.assertEqual(w["12b"], D("11000.00"))

    def test_farmer_and_no_prior_return(self):
        # Two-thirds rule: 66 2/3% of 9,000 = 6,000; no 2025 return, so line 12c = 12a.
        w = estimated_tax_2026(filing_status="single", expected_agi="60000", deductions="16100",
                               other_taxes="0", credits="0", farmer_or_fisher=True)
        self.assertEqual(w["4"], tax_2026("single", D("43900")))
        expected_12a = (w["11c"] * 2 / 3).quantize(D("0.01"))
        self.assertEqual((w["12b"], w["12a"], w["12c"]), (None, expected_12a, expected_12a))
        self.assertEqual(w["15"], (w["14a"] / 4).quantize(D("0.01")))

    def test_no_payments_needed(self):
        w = estimated_tax_2026(filing_status="single", expected_agi="30000", deductions="16100",
                               prior_year_tax="1500", prior_year_agi="30000", withholding="2000")
        self.assertEqual((w["required"], w["reason"]), (False, "line 14a is zero or less"))
        # 13,900 taxable: 1,240 + 12% x 1,500 = 1,420; 14a = 1,278 - 500 > 0 but 14b = 920.
        w = estimated_tax_2026(filing_status="single", expected_agi="30000", deductions="16100",
                               prior_year_tax="1500", prior_year_agi="30000", withholding="500")
        self.assertEqual((w["4"], w["14b"], w["required"]), (D("1420.00"), D("920.00"), False))

    def test_refusals(self):
        with self.assertRaisesRegex(ValueError, "Pub. 505"):
            estimated_tax_2026(filing_status="single", expected_agi="1", deductions="0",
                               qualified_dividends_or_capital_gain=True)
        with self.assertRaisesRegex(ValueError, "2025 AGI"):
            estimated_tax_2026(filing_status="single", expected_agi="1", deductions="0",
                               prior_year_tax="1")


if __name__ == "__main__":
    unittest.main()
