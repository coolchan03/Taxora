"""Reviewed loss-sequence CLI, display and registry integration tests."""
import contextlib
import io
import json
import unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_loss_limitations import fixture,run,with_activities,activity

BASE=Path(__file__).resolve().parents[1]/"examples"

class LossIntegrationTests(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_cli_reviewed_file(self):
        x=EXAMPLES["loss-limitations"]
        code,o,e=self.cli(["--loss-limitations",str(BASE/x["file"]),"--review-digest",x["review_digest"]])
        self.assertEqual(code,0,e);self.assertEqual(e,"")
        r=json.loads(o);self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["summary"]["net_reportable_candidate"],"-17000.00")
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_missing_stale_digest(self):
        a=["--loss-limitations",str(BASE/EXAMPLES["loss-limitations"]["file"])]
        for tail in ([],["--review-digest","0"*64]):
            code,o,e=self.cli(a+tail);self.assertEqual(code,1);self.assertEqual(o,"");self.assertIn("digest",e)
    def test_viewer_separate_suspensions(self):
        d=calculate_example(BASE,"loss-limitations");m=dict(d.summary)
        self.assertEqual(m["Basis-suspended losses"],"$6,000.00")
        self.assertEqual(m["At-risk suspended losses"],"$13,000.00")
        self.assertEqual(m["Passive suspended losses"],"$3,000.00")
        self.assertEqual(m["Special rental allowance"],"$15,000.00")
        self.assertEqual(m["Net reportable candidate"],"-$17,000.00")
        self.assertEqual(len([n for n,_ in d.groups if n.startswith("Form 6198 - ")]),3)
        self.assertTrue(filter_groups(d.groups,"Part VII - Suspended losses"))
        self.assertTrue(filter_groups(d.groups,"Loss limitation sequence"))
    def test_viewer_mismatch_does_not_show_outputs(self):
        q=fixture();q["controls"]["basis_suspended"]["amount"]="5999.99"
        d=build_display(run(q));self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Net reportable candidate",dict(d.summary))
        self.assertFalse(any(n.startswith(("Form 6198","Form 8582","Loss limitation sequence")) for n,_ in d.groups))
        self.assertTrue(any(c=="LOSS.SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_nonpassive_does_not_display_passive_form(self):
        q=with_activities(activity("A","schedule_c","nonpassive",-10,0,0,0,5))
        d=build_display(run(q))
        self.assertTrue(any(n.startswith("Form 6198") for n,_ in d.groups))
        self.assertFalse(any(n.startswith("Form 8582") for n,_ in d.groups))
    def test_pinned_example_and_filing_disabled(self):
        x=EXAMPLES["loss-limitations"];raw=(BASE/x["file"]).read_bytes()
        with self.assertRaises(ExampleError):decode_example("loss-limitations",raw+b" ")
        r=run();r["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_exact_coverage(self):
        for form,typ in (("6198","schedule"),("8582","schedule"),("at-risk","worksheet"),
                         ("passive-loss","worksheet"),("ordinary-loss-limitations","worksheet")):
            self.assertEqual(coverage(2025,"US",form,item_type=typ)["calculation"],"partial")
            self.assertEqual(coverage(2024,"US",form,item_type=typ)["calculation"],"unsupported")
            self.assertEqual(coverage(2025,"US-TX",form,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(sum(x["calculation"]=="partial" for x in registry()["entries"]),56)

