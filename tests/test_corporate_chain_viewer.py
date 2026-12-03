import unittest
from pathlib import Path
from taxora.workpaper_viewer import EXAMPLES, calculate_example, decode_example, build_display, filter_groups, ExampleError
from taxora.coverage import coverage, registry
from test_corporate_chain import fixture, run, refresh
from taxora._corporate_nodes.exchange import canonical_digest

BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="corporate-return-chain"
class ChainViewerTests(unittest.TestCase):
    def test_calculation_and_review_groups(self):
        d=calculate_example(BASE,KEY); m=dict(d.summary)
        self.assertEqual(m["Taxable income"],"$1,680.00")
        self.assertEqual(m["Total corporate tax"],"$352.80")
        self.assertEqual(m["Refund"],"$47.20")
        self.assertEqual(m["Closing unappropriated retained earnings"],"$110,000.00")
        self.assertEqual(m["Reconciled component"],"Yes")
        self.assertTrue(filter_groups(d.groups,"Schedule J"))
        self.assertTrue(filter_groups(d.groups,"Form 8990"))
        self.assertFalse(any(name.startswith("Form 1040") for name,_ in d.groups))
        self.assertEqual(sum(name=="Refund" for name,_ in d.summary),1)
        self.assertTrue(any(dg[0]=="1120.RETURN_INCOMPLETE" for dg in d.diagnostics))
    def test_m1_mismatch_visible(self):
        q=fixture();q["records"]["reconciliation"]["adjustments"]["8other"][0]["amount"]["amount"]="6952.81"
        d=build_display(run(refresh(q,"reconciliation")))
        self.assertEqual(dict(d.summary)["Reconciled component"],"No")
        self.assertTrue(any(code=="M1_RETURN_MISMATCH" and "$0.01" in msg for code,_,msg in d.diagnostics))
    def test_fixture_bytes_are_pinned(self):
        raw=(BASE/EXAMPLES[KEY]["file"]).read_bytes()
        with self.assertRaises(ExampleError):decode_example(KEY,raw+b" ")
    def test_full_return_remains_unsupported(self):
        self.assertEqual(coverage(2025,"US","1120")["calculation"],"unsupported")
        self.assertEqual(coverage(2024,"US","1120-Schedule-J",item_type="schedule")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","8990",item_type="schedule")["calculation"],"unsupported")
        self.assertEqual(len([r for r in registry()["entries"] if r["calculation"]=="partial"]),56)
    def test_filing_flags_fail_closed(self):
        r=run(fixture());r["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
