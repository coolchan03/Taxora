"""Form 461 CLI, review display and exact coverage acceptance."""
import contextlib
import io
import json
import unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_excess_business_loss import fixture,run
BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="excess-business-loss"
class Form461Integration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_reviewed_file(self):
        x=EXAMPLES[KEY]
        code,o,e=self.cli(["--"+KEY,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
        self.assertEqual(code,0,e);self.assertFalse(e)
        result=json.loads(o);self.assertEqual(result["outputs"]["excess_business_loss"],"162000.00")
        self.assertFalse(any(result[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_missing_and_stale(self):
        a=["--"+KEY,str(BASE/EXAMPLES[KEY]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_display_correct_amounts(self):
        d=calculate_example(BASE,KEY);m=dict(d.summary)
        self.assertEqual(m["Excess business loss"],"$162,000.00")
        self.assertEqual(m["Schedule 1 line 8p adjustment"],"$162,000.00")
        self.assertEqual(m["NOL carryover candidate"],"$162,000.00")
        self.assertTrue(filter_groups(d.groups,"Form 461"))
        self.assertTrue(filter_groups(d.groups,"Prior-stage suspensions"))
    def test_mismatch_suppresses_amounts(self):
        q=fixture();q["line_controls"]["2"]["amount"]="-599999.99"
        d=build_display(run(q));self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Excess business loss",dict(d.summary))
        self.assertFalse(any(n.startswith("Form 461 -") for n,_ in d.groups))
        self.assertTrue(any(c=="461.SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_pinned_example_and_filing_gates(self):
        x=EXAMPLES[KEY];raw=(BASE/x["file"]).read_bytes()
        with self.assertRaises(ExampleError):decode_example(KEY,raw+b" ")
        r=run();r["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_coverage_scoped(self):
        for form,typ in (("461","schedule"),("excess-business-loss","worksheet")):
            self.assertEqual(coverage(2025,"US",form,item_type=typ)["calculation"],"partial")
            self.assertEqual(coverage(2024,"US",form,item_type=typ)["calculation"],"unsupported")
            self.assertEqual(coverage(2025,"US-TX",form,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(sum(x["calculation"]=="partial" for x in registry()["entries"]),56)
