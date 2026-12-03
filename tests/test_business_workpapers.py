"""CLI and viewer regressions for the staged S-corp and basis workpapers."""
import contextlib
import io
import json
import unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage, registry
from taxora.workpaper_viewer import EXAMPLES, calculate_example, build_display, filter_groups, decode_example, ExampleError
from test_scorp_allocation import fixture as scorp_fixture, run as run_scorp
from test_shareholder_basis import fixture as basis_fixture, run as run_basis

BASE=Path(__file__).resolve().parents[1]/"examples"
class BusinessWorkpaperTests(unittest.TestCase):
    def cli(self,args):
        stdout,stderr=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
            code=main(args)
        return code,stdout.getvalue(),stderr.getvalue()
    def test_cli_routes_read_actual_json(self):
        for key,flag,schema in (("scorp-allocation","--scorp-allocation","taxora/scorp-allocation-workpaper/1"),
                                ("shareholder-basis","--shareholder-basis","taxora/shareholder-basis-workpaper/1")):
            with self.subTest(key=key):
                entry=EXAMPLES[key]
                code,out,err=self.cli([flag,str(BASE/entry["file"]),"--review-digest",entry["review_digest"]])
                self.assertEqual(code,0,err);self.assertEqual(json.loads(out)["schema"],schema)
                self.assertFalse(json.loads(out)["can_file"]);self.assertFalse(err)
    def test_cli_digest_required_and_stale(self):
        for key,flag in (("scorp-allocation","--scorp-allocation"),("shareholder-basis","--shareholder-basis")):
            p=str(BASE/EXAMPLES[key]["file"])
            for args in ([flag,p],[flag,p,"--review-digest","0"*64]):
                code,out,err=self.cli(args)
                self.assertEqual(code,1);self.assertFalse(out);self.assertIn("digest",err)
    def test_scorp_viewer(self):
        d=calculate_example(BASE,"scorp-allocation");m=dict(d.summary)
        self.assertEqual(m["Shareholders"],"3")
        self.assertEqual(m["Schedule K ordinary income"],"$365,000.00")
        self.assertEqual(m["Reconciled component"],"Yes")
        self.assertEqual(len([n for n,_ in d.groups if "Schedule K-1 -" in n]),3)
        self.assertTrue(filter_groups(d.groups,"Actual nondividend distributions"))
        self.assertFalse(any(n.startswith("Form 1040") for n,_ in d.groups))
    def test_scorp_mismatch_visible(self):
        q=scorp_fixture();q["page1_line22"]["amount"]="364999.99"
        d=build_display(run_scorp(q))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertTrue(any(code=="SCORP.ORDINARY_INCOME_MISMATCH" and "$0.01" in msg for code,_,msg in d.diagnostics))
    def test_basis_viewer(self):
        d=calculate_example(BASE,"shareholder-basis");m=dict(d.summary)
        self.assertEqual(m["Basis-allowed losses"],"$1,300.00")
        self.assertEqual(m["Suspended losses"],"$700.00")
        self.assertEqual(m["Loan repayment gain candidate"],"$50.00")
        self.assertTrue(filter_groups(d.groups,"Part III - Suspended carryout"))
        self.assertTrue(filter_groups(d.groups,"Ending debt basis"))
    def test_basis_mismatch_does_not_display_allowed_amounts(self):
        q=basis_fixture();q["controls"]["income_total"]["amount"]="1"
        d=build_display(run_basis(q));self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Basis-allowed losses",dict(d.summary))
        self.assertFalse(any(n.startswith("Form 7203 Part") for n,_ in d.groups))
    def test_new_examples_pinned(self):
        for key in ("scorp-allocation","shareholder-basis"):
            raw=(BASE/EXAMPLES[key]["file"]).read_bytes()
            with self.subTest(key=key),self.assertRaises(ExampleError):
                decode_example(key,raw+b" ")
    def test_exact_partial_coverage(self):
        targets=(("1120-S-Schedule-K-1","schedule"),("1120-S-shareholder-allocation","worksheet"),
                 ("7203","schedule"),("7203-shareholder-basis","worksheet"))
        for name,typ in targets:
            self.assertEqual(coverage(2025,"US",name,item_type=typ)["calculation"],"partial")
            self.assertEqual(coverage(2024,"US",name,item_type=typ)["calculation"],"unsupported")
            self.assertEqual(coverage(2025,"US-TX",name,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","1120-S")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","basis",item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),56)
