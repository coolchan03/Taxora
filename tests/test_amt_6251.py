import unittest
from taxora.amt_6251 import amt_2025, review_record, AmtError
from taxora.diagnostics import DiagnosticError

def run(**kw):
    d=dict(filing_status="single",agi="300000.00",line14="20000.00",sch1a37="0.00",salt_addback="0.00",
           refund="0.00",nol="0.00",regular_tax="40000.00",other_adjustments={},net_capital_gain="0.00",
           qualified_dividends="0.00")
    d.update(kw);return amt_2025(**d)

class Amt2025Tests(unittest.TestCase):
    def test_review_record_returns_reviewed_lines(self):
        result=review_record(dict(filing_status="single", agi="300000.00", line14="20000.00",
                                            sch1a37="0.00", salt_addback="0.00", refund="0.00", nol="0.00",
                                            regular_tax="40000.00", other_adjustments={}, net_capital_gain="0.00",
                                            qualified_dividends="0.00"))
        self.assertEqual(result["line11"], "9894.00")
        self.assertEqual(result["agi"], "300000.00")
        self.assertEqual(result["line14"], "20000.00")
        self.assertEqual(result["regular_tax"], "40000.00")

    def test_review_record_requires_complete_input_set(self):
        with self.assertRaises(AmtError):
            review_record({"filing_status": "single"})

    def test_single_26_percent_bracket(self):
        r=run()
        self.assertEqual(r["line4"],"280000.00"); self.assertEqual(r["line5"],"88100.00")
        self.assertEqual(r["line6"],"191900.00"); self.assertEqual(r["line9"],"49894.00")
        self.assertEqual(r["line11"],"9894.00")

    def test_salt_addback_increases_amti(self):
        r=run(salt_addback="10000.00")
        self.assertEqual(r["line4"],"290000.00"); self.assertEqual(r["line9"],"52494.00")

    def test_28_percent_bracket_with_subtraction(self):
        r=run(agi="420000.00",regular_tax="70000.00")
        self.assertEqual(r["line4"],"400000.00"); self.assertEqual(r["line9"],"82550.00")
        self.assertEqual(r["line11"],"12550.00")

    def test_no_amt_when_tentative_below_regular(self):
        r=run(regular_tax="60000.00")
        self.assertEqual(r["line11"],"0.00")

    def test_exemption_phase_out_single(self):
        # Line 4 = 680,000; worksheet: 88,100 - 25% x (680,000 - 626,350) = 74,687.50.
        # Line 6 = 605,312.50 at 28% less 4,782 = 164,705.50; AMT = 124,705.50.
        r=run(agi="700000.00")
        self.assertEqual(r["line4"],"680000.00"); self.assertEqual(r["line5"],"74687.50")
        self.assertEqual(r["line6"],"605312.50"); self.assertEqual(r["line9"],"164705.50")
        self.assertEqual(r["line11"],"124705.50")

    def test_exemption_zero_at_single_zero_point(self):
        # Line 4 = 978,750: exemption worksheet gives zero.
        r=run(agi="998750.00")
        self.assertEqual(r["line5"],"0.00"); self.assertEqual(r["line6"],"978750.00")

    def test_mfs_above_900350_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            run(filing_status="mfs",agi="925350.00")
        self.assertIsInstance(ctx.exception, AmtError)
        self.assertEqual(ctx.exception.diagnostic.line, "4")

    def test_unbuilt_adjustment_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            run(other_adjustments={"2c":"100.00"})
        self.assertEqual(ctx.exception.diagnostic.line, "2c")

    def test_capital_gain_worksheet_refused(self):
        with self.assertRaises(DiagnosticError) as ctx:
            run(net_capital_gain="5000.00")
        self.assertEqual(ctx.exception.diagnostic.line, "Part III")

    def test_mfs_thresholds(self):
        r=run(filing_status="mfs",agi="200000.00",line14="10000.00",regular_tax="0.00")
        self.assertEqual(r["line5"],"68500.00")
        self.assertEqual(r["line6"],"121500.00")

if __name__=="__main__":
    unittest.main()
