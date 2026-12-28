"""Hand-checked tests for the 2025 Form 1040-ES Estimated Tax Worksheet (lines 1-15)."""
import json
import unittest
from decimal import Decimal
from pathlib import Path

from taxora.form1040es import SOURCES, estimated_tax, rate_schedule_tax

ROOT = Path(__file__).resolve().parents[1]


def run(**kw):
    base = dict(filing_status="single", entries={"1": "100000", "2a": "15000"}, reviewed=True)
    base.update(kw)
    return estimated_tax(**base)


class Form1040ESRateScheduleTests(unittest.TestCase):
    def test_single_low_and_middle_income(self):
        # $10,000 single: 10% of $10,000 = $1,000.
        self.assertEqual(rate_schedule_tax(Decimal("10000"), "single"), Decimal("1000.00"))
        # $50,000 single: 1,192.50 + 12% of 36,550 + 22% of 1,525 = 5,914.00.
        self.assertEqual(rate_schedule_tax(Decimal("50000"), "single"), Decimal("5914.00"))
        # $85,000 single: 1,192.50 + 4,386 + 22% of 36,525 = 13,614.00.
        self.assertEqual(rate_schedule_tax(Decimal("85000"), "single"), Decimal("13614.00"))

    def test_high_income_agrees_with_regular_tax_rate_schedule(self):
        # ordinary_tax uses the tax computation worksheet at $100k and over.
        from taxora.individual_regular_tax import ordinary_tax
        for status, taxable in (("single", 200000), ("mfj", 400000), ("hoh", 150000), ("mfs", 150000)):
            expected, trace = ordinary_tax(taxable * 100, status, 2025)
            self.assertEqual(trace["method"], "tax_computation_worksheet")
            self.assertEqual(rate_schedule_tax(Decimal(taxable), status),
                             Decimal(expected) / Decimal(100))
        # MFJ $400,000: 2,385 + 8,772 + 24,145 + 45,096 + 32% of 5,400 = 82,126.00.
        self.assertEqual(rate_schedule_tax(Decimal("400000"), "mfj"), Decimal("82126.00"))

    def test_qss_uses_mfj_schedule(self):
        self.assertEqual(rate_schedule_tax(Decimal("400000"), "qss"),
                         rate_schedule_tax(Decimal("400000"), "mfj"))

    def test_negative_taxable_refused(self):
        with self.assertRaises(ValueError):
            rate_schedule_tax(Decimal("-1"), "single")

    def test_bad_status_refused(self):
        with self.assertRaises(ValueError):
            rate_schedule_tax(Decimal("1000"), "head of household")


class Form1040ESWorksheetTests(unittest.TestCase):
    def test_basic_single_return(self):
        # Line 3 = 100,000 - 15,000 = 85,000; tax = 13,614.00; no credits/other taxes.
        # Line 11c = 13,614.00; line 12a = 90% = 12,252.60. With no 2024 return,
        # line 12b is blank and line 12c = 12,252.60. Line 13 = 0; line 14a = 12,252.60;
        # line 14b = 11c - 13 = 13,614.00 (not less than 1,000); line 15 = 1/4 = 3,063.15.
        r = run()
        self.assertEqual(r["2c"], "15000.00")
        self.assertEqual(r["3"], "85000.00")
        self.assertEqual(r["4"], "13614.00")
        self.assertEqual(r["6"], "13614.00")
        self.assertEqual(r["8"], "13614.00")
        self.assertEqual(r["11a"], "13614.00")
        self.assertEqual(r["11c"], "13614.00")
        self.assertEqual(r["12a"], "12252.60")
        self.assertIsNone(r["12b"])
        self.assertEqual(r["12c"], "12252.60")
        self.assertEqual(r["14a"], "12252.60")
        self.assertEqual(r["14b"], "13614.00")
        self.assertEqual(r["15"], "3063.15")
        self.assertFalse(r["check_14a_yes"])
        self.assertFalse(r["check_14b_yes"])
        self.assertTrue(r["payments_required"])
        self.assertEqual(r["tax_year"], 2025)
        self.assertEqual(r["tax_rate_schedule"], "2025")
        self.assertEqual(r["sources"], SOURCES)

    def test_prior_year_tax_and_high_agi_withholding_and_overpayment(self):
        # Line 11c = 20,000; line 12a = 18,000. 2024 tax 10,000 and AGI 160,000
        # (> 150,000) gives line 12b = 11,000; line 12c = min(18,000, 11,000) = 11,000.
        # Withholding 2,000: line 14a = 9,000; line 14b = 11c - 13 = 18,000; line 15 =
        # 9,000/4 = 2,250 less a 500 overpayment credit = 1,750.00.
        r = estimated_tax(filing_status="single", entries={"1": "20000", "2a": "0", "13": "2000"},
                          line4_tax="20000", prior_year_tax="10000", prior_year_agi="160000",
                          prior_year_overpayment_applied="500", reviewed=True)
        self.assertEqual(r["11c"], "20000.00")
        self.assertEqual(r["12a"], "18000.00")
        self.assertEqual(r["12b"], "11000.00")
        self.assertEqual(r["12c"], "11000.00")
        self.assertEqual(r["14a"], "9000.00")
        self.assertEqual(r["14b"], "18000.00")
        self.assertEqual(r["15"], "1750.00")
        self.assertFalse(r["check_14b_yes"])
        self.assertTrue(r["payments_required"])

    def test_line_14a_and_line_14b_stop_rules(self):
        # 11c = 425.00: 12a = 382.50; no 2024 return; with no withholding, 14a = 382.50 and
        # 14b = 425.00 < 1,000, so stop at 14b and enter zero on line 15.
        r = run(entries={"1": "20000", "2a": "15750"})
        self.assertEqual(r["3"], "4250.00")
        self.assertEqual(r["4"], "425.00")
        self.assertEqual(r["11c"], "425.00")
        self.assertEqual(r["12a"], "382.50")
        self.assertEqual(r["14a"], "382.50")
        self.assertEqual(r["14b"], "425.00")
        self.assertTrue(r["check_14b_yes"])
        self.assertFalse(r["payments_required"])
        self.assertEqual(r["15"], "0.00")

        # Withholding covers line 12c: 14a is zero and the worksheet stops at 14a.
        r = run(entries={"1": "20000", "2a": "15750", "13": "400"})
        self.assertEqual(r["14a"], "0.00")
        self.assertIsNone(r["14b"])
        self.assertTrue(r["check_14a_yes"])
        self.assertIsNone(r["check_14b_yes"])
        self.assertFalse(r["payments_required"])
        self.assertEqual(r["15"], "0.00")

    def test_mfs_high_agi_threshold_is_75000(self):
        # 80,000 AGI: more than $75,000 for MFS (110% of 10,000) but not more than
        # $150,000 for single (10,000).
        common = dict(line4_tax="20000", prior_year_tax="10000", prior_year_agi="80000", reviewed=True)
        mfs = estimated_tax(filing_status="mfs", entries={"1": "20000"}, **common)
        single = estimated_tax(filing_status="single", entries={"1": "20000"}, **common)
        self.assertEqual(mfs["12b"], "11000.00")
        self.assertEqual(single["12b"], "10000.00")

    def test_farmer_fishing_two_thirds_and_no_high_income_increase(self):
        # 11c = 20,000 -> 12a = 2/3 of 20,000 = 13,333.33 (rounded half-up).
        # High AGI does not increase 2024 tax for a farmer/fisherman.
        r = estimated_tax(filing_status="single", entries={"1": "30000"},
                          line4_tax="20000", prior_year_tax="10000", prior_year_agi="200000",
                          farmer_or_fisherman=True, reviewed=True)
        self.assertEqual(r["12a"], "13333.33")
        self.assertEqual(r["12b"], "10000.00")
        self.assertEqual(r["12c"], "10000.00")
        self.assertEqual(r["14a"], "10000.00")
        self.assertEqual(r["15"], "2500.00")

    def test_line_6_other_line16_taxes_and_line_11b_refundable_credits(self):
        # Line 4 = 10,000; line 5 AMT = 200; other line 16 taxes = 500 -> line 6 = 10,700.
        # Line 7 credits = 700 -> line 8 = 10,000. Line 9 = 1,000; line 10 = 300 -> 11a = 11,300.
        # Line 11b = 1,300 -> 11c = 10,000.00.
        r = estimated_tax(filing_status="single", entries={
            "1": "50000", "2a": "0", "5": "200", "7": "700", "9": "1000", "10": "300", "11b": "1300"},
            line4_tax="10000", other_line16_taxes="500", reviewed=True)
        self.assertEqual(r["6"], "10700.00")
        self.assertEqual(r["8"], "10000.00")
        self.assertEqual(r["11a"], "11300.00")
        self.assertEqual(r["11c"], "10000.00")

    def test_preferential_income_requires_reviewed_line4_override(self):
        with self.assertRaisesRegex(ValueError, "Worksheets 2-5 and 2-6"):
            estimated_tax(filing_status="single", entries={"1": "100000", "2a": "15000"},
                          has_preferential_income=True, reviewed=True)
        r = estimated_tax(filing_status="single", entries={"1": "100000", "2a": "15000"},
                          has_preferential_income=True, line4_tax="12000", reviewed=True)
        self.assertEqual(r["4"], "12000.00")

    def test_line3_is_floored_at_zero_and_negative_inputs_refused(self):
        r = estimated_tax(filing_status="single", entries={"1": "10000", "2a": "12000"},
                          reviewed=True)
        self.assertEqual(r["3"], "0.00")
        self.assertEqual(r["4"], "0.00")
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "1000"}, reviewed=False)
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "-1"}, reviewed=True)
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "1000", "3": "5"}, reviewed=True)
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "100000", "2a": "15000"},
                          prior_year_agi="100000", reviewed=True)
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "100000", "2a": "15000"},
                          prior_year_overpayment_applied="-1", reviewed=True)
        with self.assertRaises(ValueError):
            estimated_tax(filing_status="single", entries={"1": "100000", "2a": "15000"},
                          prior_year_tax="100", prior_year_agi="100", farmer_or_fisherman="yes", reviewed=True)

    def test_source_hash_matches_pinned_manifest(self):
        manifest = json.loads((ROOT / "data" / "irs-2025-pdf-sha256.json").read_text())
        pinned = {f["file"]: f["sha256"] for f in manifest["files"]}
        self.assertEqual(pinned["f1040es--2025.pdf"], SOURCES["f1040es--2025.pdf"])


if __name__ == "__main__":
    unittest.main()
