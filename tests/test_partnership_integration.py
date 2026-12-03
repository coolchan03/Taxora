"""Verify partnership workpaper entry points, UI display model and coverage."""
import contextlib
import io
import json
import unittest
from pathlib import Path
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,decode_example,ExampleError
from test_partnership_workpapers import fixture,basis_fixture,allocation,run_basis

BASE=Path(__file__).resolve().parents[1]/"examples"

class PartnershipIntegrationTests(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):
            code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_actual_cli_json_routes(self):
        for key,schema in (("partnership-allocation","taxora/partnership-allocation-workpaper/1"),
                           ("partnership-basis","taxora/partnership-basis-workpaper/1")):
            x=EXAMPLES[key]
            with self.subTest(key=key):
                code,out,err=self.cli(["--"+key,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
                self.assertEqual(code,0,err);self.assertFalse(err)
                r=json.loads(out);self.assertEqual(r["schema"],schema);self.assertTrue(r["component_reconciled"])
                self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_cli_missing_and_stale_digest(self):
        for key in ("partnership-allocation","partnership-basis"):
            args=["--"+key,str(BASE/EXAMPLES[key]["file"])]
            for tail in ([],["--review-digest","0"*64]):
                code,out,err=self.cli(args+tail)
                self.assertEqual(code,1);self.assertEqual(out,"");self.assertIn("digest",err)
    def test_allocation_display(self):
        d=calculate_example(BASE,"partnership-allocation");m=dict(d.summary)
        self.assertEqual(m["Partners"],"2");self.assertEqual(m["Ordinary business income"],"$40,000.00")
        self.assertEqual(m["Reconciled component"],"Yes")
        self.assertEqual(sum("Schedule K-1 -" in n for n,_ in d.groups),2)
        self.assertTrue(filter_groups(d.groups,"Deemed cash distributions"))
        self.assertTrue(filter_groups(d.groups,"Partner liabilities"))
    def test_basis_display(self):
        d=calculate_example(BASE,"partnership-basis");m=dict(d.summary)
        self.assertEqual(m["Ending outside basis"],"$0.00");self.assertEqual(m["Basis-allowed losses"],"$4,400.00")
        self.assertEqual(m["Suspended losses"],"$10,300.00");self.assertEqual(m["Guaranteed payments excluded from basis"],"$18,000.00")
        self.assertTrue(filter_groups(d.groups,"Linked issuer source"))
        self.assertTrue(filter_groups(d.groups,"Suspended carryforward"))
        self.assertTrue(filter_groups(d.groups,"Net liability reduction"))
    def test_allocation_mismatch_diagnostic_display(self):
        q=fixture();q["page1_line23"]["amount"]="39999.99"
        d=build_display(allocation(q))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertTrue(any(c=="1065.CONTROL_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_basis_mismatch_display_has_no_allowed_amounts(self):
        q=basis_fixture();q["carryin_controls"]["2"]["amount"]="499.99"
        d=build_display(run_basis(q))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertNotIn("Basis-allowed losses",dict(d.summary))
        self.assertFalse(any(n.startswith("Partner basis worksheet") for n,_ in d.groups))
    def test_pinned_bytes_and_false_filing_flags(self):
        for key in ("partnership-allocation","partnership-basis"):
            raw=(BASE/EXAMPLES[key]["file"]).read_bytes()
            with self.assertRaises(ExampleError):decode_example(key,raw+b" ")
        r=run_basis();r["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_partial_targets_only(self):
        for name,typ in (("1065-ordinary-income","worksheet"),("1065-Schedule-K-1","schedule"),
                         ("1065-fixed-allocation","worksheet"),("1065-outside-basis","worksheet")):
            r=coverage(2025,"US",name,item_type=typ)
            self.assertEqual(r["calculation"],"partial");self.assertFalse(r["return_complete"])
            self.assertEqual(coverage(2024,"US",name,item_type=typ)["calculation"],"unsupported")
            self.assertEqual(coverage(2025,"US-TX",name,item_type=typ)["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","1065")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","Schedule-K-1",item_type="schedule")["calculation"],"unsupported")
        self.assertEqual(sum(x["calculation"]=="partial" for x in registry()["entries"]),55)

