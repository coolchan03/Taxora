"""Recomputed K-1 source inventory CLI and Workpapers display."""
import contextlib,io,json,unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_linked_k1 import fixture,run,link
BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="linked-k1"
class K1Integration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_reviewed_sources(self):
        x=EXAMPLES[KEY]
        code,o,e=self.cli(["--"+KEY,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
        self.assertEqual(code,0,e);self.assertFalse(e)
        r=json.loads(o);self.assertEqual(len(r["entries"]),2)
        self.assertEqual(r["source_income_totals"]["interest"],"708.60")
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_digest_required(self):
        a=["--"+KEY,str(BASE/EXAMPLES[KEY]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_display_multiple_issuers_and_provenance(self):
        d=calculate_example(BASE,KEY);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Reviewed interest source total"],"$708.60")
        self.assertEqual(sum(n.startswith("Linked Schedule K-1 -") for n,_ in d.groups),2)
        self.assertTrue(filter_groups(d.groups,"Issuer calculation provenance"))
        self.assertTrue(filter_groups(d.groups,"Unresolved issuer items"))
    def test_mismatch_suppresses_totals_preserves_source_evidence(self):
        q=fixture();q["income_controls"]["interest"]["amount"]="599.99"
        d=build_display(run(q));self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Reviewed interest source total",dict(d.summary))
        self.assertTrue(filter_groups(d.groups,"Linked Schedule K-1"))
        self.assertTrue(any(c=="K1.SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_pinned_example_and_filing_gates(self):
        x=EXAMPLES[KEY]
        with self.assertRaises(ExampleError):decode_example(KEY,(BASE/x["file"]).read_bytes()+b" ")
        r=run();r["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_coverage_not_a_complete_return(self):
        n="linked-k1-source-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),69)
