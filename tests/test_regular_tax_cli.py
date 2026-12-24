import unittest,io,json,copy
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout,redirect_stderr
from taxora.individual_workpapers import run,SCHEMA,TARGETS
from taxora.individual_regular_tax import VERSION,QBI_VERSION
from taxora.individual_payroll import digest,WorkpaperError
from taxora.coverage import coverage,registry
from taxora import __main__ as cli
from test_individual_regular_tax import fixture,chain_fixture,chain_pins,cap,item
import test_individual_regular_tax as tax_test_helpers
from taxora.workpaper_viewer import calculate_example,EXAMPLES,build_display,filter_groups
def envelope(name,records):
    return dict(schema=SCHEMA,tax_year=2025,workpaper=name,records=records,trusted=chain_pins(records))
def qbi_example():
    q,p=fixture(agi="100000",ded="15750",capital=cap("schedule_d","2000",st="-5000",lt="20000",net="15000",seven="15000"),
        items=[item("business","50000")],line13a="10000",line15="74250",line16="10065")
    return envelope("regular-tax",dict(tax=q,qbi_prior=p))
def refund_example():
    return envelope("income-tax-settlement",tax_test_helpers.Composition().settlement())

class Routes(unittest.TestCase):
    def test_route_count(self):self.assertEqual(len(TARGETS),19)
    def test_regular_tax(self):
        r=run(qbi_example());self.assertEqual(r["1040_line_candidates"]["13a"],"10000.00")
        self.assertEqual(r["1040_line_candidates"]["16"],"10065.00")
    def test_income_chain(self):
        r=run(envelope("income-regular-tax",chain_fixture()))
        self.assertEqual(r["1040_line_candidates"]["16"],"2105.00")
        self.assertEqual(r["1040_line_candidates"]["11a"],"43780.00")
    def test_refund_chain(self):
        r=run(refund_example());self.assertEqual(r["1040_line_candidates"]["35a"],"395.00")
        self.assertEqual(r["1040_line_candidates"]["25b"],"2500.00")
    def test_missing_receipt(self):
        r=chain_fixture();del r["qbi_prior"]
        with self.assertRaises(WorkpaperError):run(envelope("income-regular-tax",r))
    def test_stale_nested_receipt(self):
        q=refund_example();q["records"]["income_chain"]["records"]["deductions"]["agi"]="999"
        q["trusted"]["income_chain"]=digest(q["records"]["income_chain"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_year(self):
        q=qbi_example();q["tax_year"]=2026
        with self.assertRaises(WorkpaperError):run(q)
    def test_refund_cli(self):
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=refund_example()),redirect_stdout(out):
            code=cli.main(["--individual-workpaper","synthetic.json"])
        self.assertEqual(code,0)
        self.assertEqual(json.loads(out.getvalue())["1040_line_candidates"]["35a"],"395.00")
    def test_no_partial_failure_output(self):
        q=refund_example();q["records"]["tax"]["controls"]["16"]="100"
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=q),redirect_stdout(out),redirect_stderr(io.StringIO()):
            code=cli.main(["--individual-workpaper","synthetic.json"])
        self.assertNotEqual(code,0);self.assertFalse(out.getvalue())
    def test_coverage(self):
        for name,kind,version in (("8995","schedule",QBI_VERSION),("regular-income-tax","worksheet",VERSION),
            ("qualified-dividends-capital-gain-tax","worksheet",VERSION),("individual-tax-chain","worksheet",VERSION)):
            r=coverage(2025,"US",name,item_type=kind)
            self.assertEqual(r["package"],version);self.assertFalse(r["return_complete"])
            self.assertEqual(coverage(2026,"US",name,item_type=kind)["calculation"],"partial")
            self.assertEqual(coverage(2027,"US",name,item_type=kind)["calculation"],"unsupported")
        self.assertEqual(len([r for r in registry()["entries"] if r["calculation"]=="partial"]),76)
        self.assertEqual(coverage(2025,"US","1040")["calculation"],"unsupported")
    def test_qbi_view(self):
        d=build_display(run(qbi_example()))
        self.assertEqual(dict(d.summary)["Regular federal income tax"],"$10,065.00")
        self.assertEqual(dict(d.summary)["QBI deduction"],"$10,000.00")
        self.assertTrue(any("Form 8995" in g for g,_ in d.groups))
        self.assertTrue(any("Qualified dividends" in g for g,_ in d.groups))
    def test_refund_view(self):
        d=build_display(run(refund_example()))
        m=dict(d.summary)
        self.assertEqual(m["Adjusted gross income"],"$43,780.00")
        self.assertEqual(m["Regular federal income tax"],"$2,105.00")
        self.assertEqual(m["Refund"],"$395.00")
        self.assertTrue(filter_groups(d.groups,"taxable income"))
        self.assertTrue(any("Form 1040 - Tax, payments" in g for g,_ in d.groups))
    def test_review_only(self):
        for q in (qbi_example(),refund_example()):
            r=run(q);self.assertTrue(all(r[k] is False for k in ("can_finalize","can_file","can_efile")))
