"""Reviewed Form 172 CLI, display and coverage."""
import contextlib, io, json, unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage, registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_individual_nol import fixture,run
BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="individual-nol"
class NOLIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_reviewed(self):
        x=EXAMPLES[KEY]
        code,o,e=self.cli(["--"+KEY,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
        self.assertEqual(code,0,e);self.assertFalse(e)
        r=json.loads(o);self.assertEqual(r["outputs"]["total_carryout_candidate"],"337750.00")
        self.assertFalse(r["can_file"])
    def test_missing_and_stale_digest(self):
        a=["--"+KEY,str(BASE/EXAMPLES[KEY]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_display_amounts(self):
        d=calculate_example(BASE,KEY);s=dict(d.summary)
        self.assertEqual(s["Ordinary current-year NOL"],"$175,750.00")
        self.assertEqual(s["Excess business loss carryover"],"$162,000.00")
        self.assertEqual(s["Total carryout candidate"],"$337,750.00")
        self.assertTrue(filter_groups(d.groups,"Form 172"))
        self.assertTrue(filter_groups(d.groups,"Next-year unapproved vintages"))
    def test_mismatch_fail_closed(self):
        q=fixture();q["controls"]["schedule1_line8p"]["amount"]="162000.01"
        d=build_display(run(q));self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Total carryout candidate",dict(d.summary))
        self.assertTrue(any(c=="172.SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_pinned_source_and_filing_gates(self):
        x=EXAMPLES[KEY]
        with self.assertRaises(ExampleError):decode_example(KEY,(BASE/x["file"]).read_bytes()+b" ")
        r=run();r["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_scoped_coverage(self):
        for name,typ in (("172","schedule"),("individual-nol-continuity","worksheet")):
            self.assertEqual(coverage(2025,"US",name,item_type=typ)["calculation"],"partial")
            self.assertEqual(coverage(2024,"US",name,item_type=typ)["calculation"],"unsupported")
            self.assertEqual(coverage(2025,"US-TX",name,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),64)
