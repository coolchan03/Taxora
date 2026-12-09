"""Linked issuer, recipient basis and ordinary activity CLI and display tests."""
import contextlib,io,json,unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_linked_k1_loss import fixture,run,refresh,refresh_loss
BASE=Path(__file__).resolve().parents[1]/"examples"
STOCK="linked-k1-loss-stock";PARTNER="linked-k1-loss-partner"
class LinkedActivityIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_both_issuer_types(self):
        for key,form,count in ((STOCK,"1120S",1),(PARTNER,"1065",2)):
            x=EXAMPLES[key]
            code,o,e=self.cli(["--linked-k1-loss",str(BASE/x["file"]),"--review-digest",x["review_digest"]])
            self.assertEqual(code,0,e);self.assertFalse(e)
            r=json.loads(o);self.assertTrue(r["component_reconciled"])
            self.assertEqual(r["basis_receipts"][0]["issuer_form"],form)
            self.assertEqual(len(r["activity_links"]),count)
            self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_digest_required(self):
        a=["--linked-k1-loss",str(BASE/EXAMPLES[STOCK]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_stock_display(self):
        d=calculate_example(BASE,STOCK);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Net reportable candidate"],"$0.00")
        self.assertEqual(s["Passive suspended losses"],"$500.00")
        self.assertTrue(filter_groups(d.groups,"Recipient basis receipt"))
        self.assertTrue(filter_groups(d.groups,"Form 6198"))
        self.assertTrue(filter_groups(d.groups,"Form 8582"))
    def test_partner_display(self):
        d=calculate_example(BASE,PARTNER);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(len([n for n,_ in d.groups if n.startswith("Issuer and basis activity - ")]),2)
        self.assertTrue(filter_groups(d.groups,"Form 8582 - Loss and rental allowance"))
        self.assertTrue(filter_groups(d.groups,"Loss limitation sequence - rent"))
    def test_mismatch_suppresses_nested_outputs(self):
        q=fixture();q["loss_review"]["activities"][0]["basis_suspended"]["amount"]="0.00"
        refresh_loss(q["loss_review"]);d=build_display(run(refresh(q)))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Net reportable candidate",dict(d.summary))
        self.assertFalse(filter_groups(d.groups,"Form 6198"))
        self.assertTrue(filter_groups(d.groups,"Issuer-to-activity reconciliation differences"))
    def test_pinned_examples_and_filing_gates(self):
        for key in (STOCK,PARTNER):
            with self.assertRaises(ExampleError):decode_example(key,(BASE/EXAMPLES[key]["file"]).read_bytes()+b" ")
        r=run();r["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
        r=run();r["loss_result"]["can_efile"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_coverage_scoped(self):
        n="linked-k1-activity-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),63)
