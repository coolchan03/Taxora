"""Integrated linked ordinary loss and NOL chain, CLI and review-only display."""
import contextlib,io,json,unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_linked_k1_nol import fixture,run,refresh
BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="linked-k1-nol-chain"
class LinkedNOLIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_recomputed_chain(self):
        x=EXAMPLES[KEY]
        code,o,e=self.cli(["--linked-k1-nol",str(BASE/x["file"]),"--review-digest",x["review_digest"]])
        self.assertEqual(code,0,e);self.assertFalse(e)
        r=json.loads(o);self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["summary"]["total_carryout_candidate"],"350000.00")
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_digest_required(self):
        a=["--linked-k1-nol",str(BASE/EXAMPLES[KEY]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_display(self):
        d=calculate_example(BASE,KEY);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Basis suspended losses"],"$30,000.00")
        self.assertEqual(s["At-risk suspended losses"],"$30,000.00")
        self.assertEqual(s["Excess business loss"],"$37,000.00")
        self.assertEqual(s["Total NOL carryout candidate"],"$350,000.00")
        self.assertTrue(filter_groups(d.groups,"Form 461"))
        self.assertTrue(filter_groups(d.groups,"Form 172"))
    def test_mismatch_suppresses_final_outputs(self):
        q=fixture();q["nol_review"]["controls"]["schedule1_line8p"]["amount"]="36999.99"
        d=build_display(run(refresh(q)))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Total NOL carryout candidate",dict(d.summary))
        self.assertFalse(filter_groups(d.groups,"Form 172"))
        self.assertTrue(filter_groups(d.groups,"Loss chain reviewed stages"))
    def test_pinned_example(self):
        with self.assertRaises(ExampleError):decode_example(KEY,(BASE/EXAMPLES[KEY]["file"]).read_bytes()+b" ")
    def test_filing_gates(self):
        for k in ("can_finalize","can_file","can_efile"):
            r=run();r[k]=True
            with self.assertRaises(ExampleError):build_display(r)
            r=run();r["form172_result"][k]=True
            with self.assertRaises(ExampleError):build_display(r)
    def test_coverage_scoped(self):
        n="linked-k1-nol-chain-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),59)
