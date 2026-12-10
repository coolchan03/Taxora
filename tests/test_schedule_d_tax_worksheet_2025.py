"""Schedule D Tax Worksheet (2025) rough draft: 0/15/20 band arithmetic, consistency with the
ordinary tax computation. Expected values: ordinary tax on the non-gain part (taxable 50,000,
single, 5,920.00) plus the 15% band on the 10,000 gain (1,500.00)."""
import unittest

from taxora.schedule_d_tax_worksheet_2025 import ScheduleDTaxWorksheetError, tax


class ScheduleDTaxWorksheetDraft(unittest.TestCase):
    def test_gain_taxed_at_fifteen_percent(self):
        r = tax(taxable_income="60000.00", net_capital_gain="10000.00", filing_status="single")
        self.assertEqual(r["tax"], "7420.00")  # 5,920.00 ordinary on 50,000 + 1,500.00 at 15%

    def test_refusals(self):
        with self.assertRaises(ScheduleDTaxWorksheetError):
            tax(taxable_income="60000.00", net_capital_gain="10000.00", filing_status="single",
                line18_28pct_gain="100.00")
        with self.assertRaises(ScheduleDTaxWorksheetError):
            tax(taxable_income="60000.00", net_capital_gain="0.00", filing_status="single")
        with self.assertRaises(ScheduleDTaxWorksheetError):
            tax(taxable_income="60000.00", net_capital_gain="1.00", filing_status="xyz")


if __name__ == "__main__":
    unittest.main()
