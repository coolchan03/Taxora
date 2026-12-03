"""Issuer-linked shareholder and partner basis CLI and Workpapers display."""
import contextlib,io,json,unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_linked_basis import stock,partner,run,refresh,refresh_stock
BASE=Path(__file__).resolve().parents[1]/"examples"
STOCK="linked-k1-basis-stock"
PARTNER="linked-k1-basis-partner"
class LinkedBasisIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_both_issuer_types(self):
        for key,form,allowed in ((STOCK,"1120S","1042.00"),(PARTNER,"1065","4400.00")):
            x=EXAMPLES[key]
            code,o,e=self.cli(["--linked-k1-basis",str(BASE/x["file"]),"--review-digest",x["review_digest"]])
            self.assertEqual(code,0,e);self.assertFalse(e)
            r=json.loads(o);self.assertEqual(r["issuer_form"],form)
            self.assertEqual(r["basis_result"]["outputs"]["basis_allowed_losses"],allowed)
            self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_digest_required(self):
        a=["--linked-k1-basis",str(BASE/EXAMPLES[STOCK]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_stock_viewer(self):
        d=calculate_example(BASE,STOCK);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Basis-allowed losses"],"$1,042.00")
        self.assertEqual(s["Suspended losses"],"$3,896.00")
        self.assertEqual(s["Loan repayment gain candidate"],"$80.00")
        self.assertTrue(filter_groups(d.groups,"Issuer-to-basis reconciliation differences"))
        self.assertTrue(filter_groups(d.groups,"Form 7203 Part III"))
    def test_partner_viewer(self):
        d=calculate_example(BASE,PARTNER);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Basis-allowed losses"],"$4,400.00")
        self.assertEqual(s["Suspended losses"],"$10,300.00")
        self.assertTrue(filter_groups(d.groups,"Partner basis worksheet"))
    def test_mismatch_suppresses_nested_results(self):
        q=stock();q["basis"]["loss_items"][0]["current"]["amount"]="3999.99";refresh_stock(q["basis"])
        d=build_display(run(refresh(q)));s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"No")
        self.assertNotIn("Basis-allowed losses",s)
        self.assertTrue(filter_groups(d.groups,"Issuer-to-basis reconciliation differences"))
        self.assertFalse(filter_groups(d.groups,"Form 7203 Part III"))
        self.assertTrue(any("0.01" in m for _,_,m in d.diagnostics))
    def test_pinned_examples_and_filing_gates(self):
        for key in (STOCK,PARTNER):
            with self.assertRaises(ExampleError):decode_example(key,(BASE/EXAMPLES[key]["file"]).read_bytes()+b" ")
        r=run();r["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
        r=run();r["basis_result"]["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_coverage_scoped(self):
        n="linked-k1-basis-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),55)
