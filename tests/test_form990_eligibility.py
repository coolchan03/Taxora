"""Form 990 family filing eligibility. Synthetic amounts only.

Source: references/federal/irs/2025/i990--2025.pdf, "Who Must File" (Form 990 thresholds $200,000
gross receipts or $500,000 total assets; Form 990-N if normally gross receipts are $50,000 or less).
"""
import unittest

from taxora.form990_eligibility import filing_requirement


class Form990EligibilityTests(unittest.TestCase):
    def test_form_990_when_receipts_reach_200000(self):
        self.assertEqual(filing_requirement(gross_receipts_normally="200000", gross_receipts="200000",
                                            total_assets="1000"), "form_990")

    def test_form_990_when_assets_reach_500000(self):
        self.assertEqual(filing_requirement(gross_receipts_normally="10000", gross_receipts="10000",
                                            total_assets="500000"), "form_990")

    def test_990n_when_normally_50000_or_less(self):
        self.assertEqual(filing_requirement(gross_receipts_normally="50000", gross_receipts="50000",
                                            total_assets="1000"), "form_990_n")

    def test_990n_not_used_when_organization_chooses_990_or_ez(self):
        self.assertEqual(filing_requirement(gross_receipts_normally="10000", gross_receipts="10000",
                                            total_assets="1000", chooses_990_or_ez=True),
                         "form_990_or_ez_or_review")

    def test_exception_organizations_refused(self):
        with self.assertRaises(ValueError):
            filing_requirement(gross_receipts_normally="1", gross_receipts="1", total_assets="1",
                               section_509a3=True)

    def test_missing_input_refused(self):
        with self.assertRaises(ValueError):
            filing_requirement(gross_receipts_normally=None, gross_receipts="1", total_assets="1")


if __name__ == "__main__":
    unittest.main()
