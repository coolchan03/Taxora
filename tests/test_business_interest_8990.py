import unittest
from taxora.business_interest_8990 import form8990, form8990_rollforward, review_record, Form8990Error

def run(**kw):
    d=dict(current_bie="40000.00",carryforward="0.00",taxable_income="100000.00",avg_gross_receipts="5000000.00",
           bii="0.00",floor_plan="0.00",adjustments={})
    d.update(kw);return form8990(**d)

class Form8990Tests(unittest.TestCase):
    def test_review_record(self):
        result=review_record({"inputs":{"current_bie":"100.00","carryforward":"0.00","taxable_income":"1000.00",
            "avg_gross_receipts":"32000000.00","bii":"0.00","floor_plan":"0.00","adjustments":{}}})
        self.assertEqual(result["line31"],"0.00")
    def test_review_record_rejects_extra_fields(self):
        with self.assertRaises(Form8990Error):
            review_record({"inputs":{},"extra":True})
    def test_limit_is_30_percent_of_adjusted_taxable_income(self):
        r=run(avg_gross_receipts="40000000.00")
        self.assertEqual(r["line26"],"30000.00"); self.assertEqual(r["line30"],"30000.00")
        self.assertEqual(r["line31"],"10000.00")

    def test_small_business_exempt_from_limit(self):
        r=run(avg_gross_receipts="5000000.00")
        self.assertTrue(r["small_business"]); self.assertEqual(r["line30"],"40000.00"); self.assertEqual(r["line31"],"0.00")

    def test_interest_below_limit_fully_deductible(self):
        r=run(current_bie="20000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line30"],"20000.00"); self.assertEqual(r["line31"],"0.00")

    def test_carryforward_adds_to_line_5(self):
        r=run(carryforward="5000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line5"],"45000.00"); self.assertEqual(r["line30"],"30000.00")
        self.assertEqual(r["line31"],"15000.00")
        self.assertEqual(r["carryforward_out"],"15000.00")

    def test_business_interest_income_adds_to_limit(self):
        r=run(bii="10000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line29"],"40000.00"); self.assertEqual(r["line30"],"40000.00")

    def test_negative_taxable_income_gives_zero_limit(self):
        r=run(taxable_income="-50000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line26"],"0.00"); self.assertEqual(r["line30"],"0.00")

    def test_unknown_adjustment_line_refused(self):
        from taxora.diagnostics import DiagnosticError
        with self.assertRaises(DiagnosticError) as cm:
            run(adjustments={"21":"100.00"})
        self.assertEqual(cm.exception.diagnostic.line, "21")

    def test_addition_lines_7_to_15_raise_adjusted_taxable_income(self):
        # Line 16 = 20,000 (line 11 depreciation); line 22 = 100,000 + 20,000 = 120,000; line 26 = 36,000.
        r=run(current_bie="50000.00",avg_gross_receipts="40000000.00",adjustments={"11":"20000.00"})
        self.assertEqual(r["line16"],"20000.00"); self.assertEqual(r["line22"],"120000.00")
        self.assertEqual(r["line26"],"36000.00"); self.assertEqual(r["line31"],"14000.00")

    def test_reduction_lines_17_to_20_lower_adjusted_taxable_income(self):
        # Line 21 = 5,000 (line 18 business interest income not pass-through); line 22 = 95,000; line 26 = 28,500.
        r=run(current_bie="50000.00",avg_gross_receipts="40000000.00",adjustments={"18":"5000.00"})
        self.assertEqual(r["line21"],"5000.00"); self.assertEqual(r["line22"],"95000.00")
        self.assertEqual(r["line26"],"28500.00")

    def test_adjusted_taxable_income_negative_after_reductions_gives_zero_limit(self):
        r=run(taxable_income="10000.00",avg_gross_receipts="40000000.00",adjustments={"20":"50000.00"})
        self.assertEqual(r["line22"],"-40000.00"); self.assertEqual(r["line26"],"0.00")

    def test_negative_addition_refused(self):
        from taxora.diagnostics import DiagnosticError
        with self.assertRaises(DiagnosticError) as cm:
            run(adjustments={"7":"-1.00"})
        self.assertEqual(cm.exception.diagnostic.line, "7")

    def test_negative_interest_carries_form_diagnostic(self):
        from taxora.diagnostics import DiagnosticError
        with self.assertRaises(DiagnosticError) as cm:
            run(current_bie="-1.00")
        self.assertEqual(cm.exception.diagnostic.form, "Form 8990")
        self.assertEqual(cm.exception.diagnostic.line, "7")
        self.assertTrue(cm.exception.diagnostic.fix)

    def test_multi_year_rollforward_carries_excess_to_next_year(self):
        first = dict(current_bie="50000.00", taxable_income="100000.00",
                     avg_gross_receipts="40000000.00", bii="0.00", floor_plan="0.00",
                     adjustments={})
        second = dict(current_bie="10000.00", taxable_income="200000.00",
                      avg_gross_receipts="40000000.00", bii="0.00", floor_plan="0.00",
                      adjustments={})
        result = form8990_rollforward([
            {"tax_year": 2025, **first}, {"tax_year": 2026, **second}
        ])
        self.assertEqual(result["years"][0]["carryforward_in"], "0.00")
        self.assertEqual(result["years"][0]["carryforward_out"], "20000.00")
        self.assertEqual(result["years"][1]["carryforward_in"], "20000.00")
        self.assertEqual(result["ending_carryforward"], "0.00")

    def test_multi_year_rollforward_requires_consecutive_years(self):
        with self.assertRaises(Form8990Error):
            form8990_rollforward([{"tax_year": 2025, **{
                "current_bie": "0", "taxable_income": "0", "avg_gross_receipts": "0",
                "bii": "0", "floor_plan": "0", "adjustments": {}}},
                {"tax_year": 2027, **{
                "current_bie": "0", "taxable_income": "0", "avg_gross_receipts": "0",
                "bii": "0", "floor_plan": "0", "adjustments": {}}}])

if __name__=="__main__":
    unittest.main()
