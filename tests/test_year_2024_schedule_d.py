"""2024 Schedule D, worksheets and capital path, hand-checked against f1040sd--2024.pdf and
i1040sd--2024.pdf."""
import unittest

from taxora.form1040_from_data import FromDataError, form1040_from_data
from taxora.form8824_part3 import part3
from taxora.individual_payroll import WorkpaperError
from taxora.schedule_d_1040 import schedule_d
from taxora.schedule_d_tax_worksheet import schedule_d_tax

ZERO = {k: "0" for k in ("1z", "2b", "3a", "3b", "4b", "5b", "6b", "13b", "25d", "26", "30")}


def row(box, proceeds, cost):
    return dict(box=box, description="x", proceeds=proceeds, cost=cost, adjustment="0", code="", reviewed=True)


class ScheduleD2024(unittest.TestCase):
    def test_boxes_g_to_l_are_2025_only(self):
        with self.assertRaises(WorkpaperError):
            schedule_d(filing_status="single", rows=[row("G", "10", "5")], tax_year=2024)
        schedule_d(filing_status="single", rows=[row("G", "10", "5")])

    def test_loss_limit_and_2023_carryover(self):
        # 2023: line 15 income 50,000, line 21 loss 3,000, short-term loss 8,000.
        # Worksheet line 4 = 3,000; line 8 = 8,000 - 3,000 = 5,000.
        r = schedule_d(filing_status="mfs", tax_year=2024, prior_year={
            "f1040_line15": "50000", "line21_loss": "3000", "sd_line7": "-8000", "sd_line15": "0"})
        self.assertEqual((r["lines"]["6"], r["lines"]["16"], r["lines"]["21"]),
                         ("-5000.00", "-5000.00", "-1500.00"))

    def test_tax_worksheet_2024_thresholds(self):
        # Single, taxable 300,000, long-term gain 20,000 of which 1250 gain 10,000.
        # Lines 13=10,000, 14=290,000, 19=191,950, 21=280,000, 31 = 10,000 x 15% = 1,500,
        # 40 = 10,000 x 25% = 2,500, 44 (Tax Computation Worksheet, 280,000) = 68,374.75.
        tax, t = schedule_d_tax(30_000_000, 0, 2_000_000, 2_000_000, 0, 1_000_000, "single", tax_year=2024)
        l = t["line_candidates"]
        self.assertEqual((l["15"], l["19"], l["26"]), ("47025.00", "191950.00", "518900.00"))
        self.assertEqual((l["31"], l["40"], l["44"]), ("1500.00", "2500.00", "68374.75"))
        self.assertEqual(tax, 7_237_475)

    def test_form_1040_path(self):
        out = form1040_from_data(filing_status="single", itemized=False, tax_year=2024,
                                 lines=dict(ZERO, **{"1z": "100000", "12e": "14600"}),
                                 capital={"schedule_d": {"rows": [row("D", "30000", "10000")]}})
        # Taxable 105,400; 20,000 gain at 15% = 3,000; 2024 table tax on 85,400 = 13,847.
        self.assertEqual(out["form1040"]["7a"], "20000.00")
        self.assertEqual(out["form1040"]["15"], "105400.00")
        self.assertEqual(out["trace"]["line16_method"], "qualified_dividends_capital_gain_tax_worksheet")
        self.assertEqual(out["form1040"]["16"], "16847.00")

    def test_form_1040_uses_2024_tax_worksheet_and_amt_part3(self):
        out = form1040_from_data(filing_status="single", itemized=False, tax_year=2024,
                                 lines=dict(ZERO, **{"1z": "94600", "12e": "14600"}),
                                 capital={"schedule_d": {"line12": "20000",
                                                         "section_1250": {"reported_other": "10000"}}})
        self.assertEqual(out["trace"]["line16_method"], "schedule_d_tax_worksheet")
        self.assertEqual(out["trace"]["schedule_d_tax_worksheet"]["line_candidates"]["19"], "100000.00")
        self.assertIn("part3", out["trace"]["form6251"])

    def test_8824_and_4684_must_match_the_year(self):
        kw = dict(basis_like_kind_given="100000", fmv_like_kind_received="120000", cash_received="10000",
                  line22_character="1231", reviewed=True)
        inputs = dict(filing_status="single", itemized=False, tax_year=2024,
                      lines=dict(ZERO, **{"1z": "1000", "12e": "14600"}))
        with self.assertRaisesRegex(FromDataError, "must be 2024 results"):
            form1040_from_data(capital={"schedule_d": {}, "form8824": [part3(**kw)]}, **inputs)
        # Realized gain 30,000, recognized = cash 10,000 (section 1231) -> Form 4797 -> Schedule D line 11.
        out = form1040_from_data(capital={"schedule_d": {}, "form8824": [part3(tax_year=2024, **kw)]}, **inputs)
        self.assertEqual(out["form1040"]["7a"], "10000.00")
