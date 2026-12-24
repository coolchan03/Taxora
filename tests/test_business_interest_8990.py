import unittest
from taxora.business_interest_8990 import form8990, Form8990Error

def run(**kw):
    d=dict(current_bie="40000.00",carryforward="0.00",taxable_income="100000.00",avg_gross_receipts="5000000.00",
           bii="0.00",floor_plan="0.00",adjustments={},partner_excess_bie="0.00",
           tax_shelter=False,has_partner_excess_business_interest_expense=False,pass_through_bii="0.00")
    d.update(kw);return form8990(**d)

class Form8990Tests(unittest.TestCase):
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

    def test_business_interest_income_adds_to_limit(self):
        r=run(bii="10000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line29"],"40000.00"); self.assertEqual(r["line30"],"40000.00")

    def test_negative_taxable_income_gives_zero_limit(self):
        r=run(taxable_income="-50000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["line26"],"0.00"); self.assertEqual(r["line30"],"0.00")

    def test_unknown_adjustment_line_refused(self):
        with self.assertRaises(Form8990Error):
            run(adjustments={"21":"100.00"})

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
        self.assertEqual(r["line22"],"0.00"); self.assertEqual(r["line26"],"0.00")

    def test_negative_addition_refused(self):
        with self.assertRaises(Form8990Error):
            run(adjustments={"7":"-1.00"})

    def test_partnership_excess_interest_is_in_line5_and_carryforward(self):
        # Form 8990 (Rev. 12-2025), p. 1 line 3; hand calc: line5=40,000+5,000=45,000.
        r=run(current_bie="40000.00",partner_excess_bie="5000.00",avg_gross_receipts="40000000.00",
              has_partner_excess_business_interest_expense=True)
        self.assertEqual(r["line5"],"45000.00")
        self.assertEqual(r["line30"],"30000.00")
        self.assertEqual(r["line31"],"15000.00")

    def test_tax_shelter_does_not_use_small_business_exception(self):
        # Instructions pp. 1, 9: small-business exclusion does not cover tax shelters.
        r=run(avg_gross_receipts="5000000.00",tax_shelter=True)
        self.assertFalse(r["small_business"])
        self.assertEqual(r["line30"],"30000.00")
        self.assertEqual(r["line31"],"10000.00")

    def test_small_business_with_partner_excess_interest_still_applies_limitation(self):
        # Instructions p. 1: small-business exclusion requires no excess business interest expense from a partnership.
        r=run(avg_gross_receipts="5000000.00",partner_excess_bie="5000.00",
              has_partner_excess_business_interest_expense=True)
        self.assertFalse(r["small_business"])
        self.assertEqual(r["line5"],"45000.00")
        self.assertEqual(r["line31"],"15000.00")

    def test_pass_through_business_interest_income_flows_to_lines24_25_27(self):
        # Form 8990 line 24 sums Schedule A col (g) and Schedule B col (d); line 25 feeds line 27.
        r=run(current_bie="40000.00",avg_gross_receipts="40000000.00",bii="1000.00",
              pass_through_bii="250.00")
        self.assertEqual(r["line23"],"1000.00")
        self.assertEqual(r["line24"],"250.00")
        self.assertEqual(r["line25"],"1250.00")
        self.assertEqual(r["line27"],"1250.00")
        self.assertEqual(r["line30"],"31250.00")
        self.assertEqual(r["line31"],"8750.00")

    def test_floor_plan_interest_is_added_to_line20_and_line28(self):
        # Form 8990 (Rev. 12-2025), lines 4, 20, 28: 5,000 is excluded from limitation twice as instructed.
        # Hand trace: line5=45,000; ATI=95,000; line26=28,500; line29=33,500; line31=11,500.
        r=run(current_bie="40000.00",floor_plan="5000.00",avg_gross_receipts="40000000.00")
        self.assertEqual(r["lines"]["20"],"5000.00")
        self.assertEqual(r["lines"]["28"],"5000.00")
        self.assertEqual(r["line5"],"45000.00")
        self.assertEqual(r["line22"],"95000.00")
        self.assertEqual(r["line29"],"33500.00")
        self.assertEqual(r["line31"],"11500.00")

if __name__=="__main__":
    unittest.main()
