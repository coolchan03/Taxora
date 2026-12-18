import unittest
from pathlib import Path
from taxora.workpaper_viewer import calculate_example, build_display, decode_example, filter_groups, EXAMPLES, ExampleError
from test_corporate_workpapers import fixture, run

BASE=Path(__file__).resolve().parents[1]/"examples"
KEY="corporate-reconciliation"

class CorporateViewerTests(unittest.TestCase):
    def test_pinned_example(self):
        view=calculate_example(BASE,KEY)
        summary=dict(view.summary)
        self.assertEqual(summary["Closing assets"],"$180,000.00")
        self.assertEqual(summary["Income before NOL and special deductions"],"$100,000.00")
        self.assertEqual(summary["Closing unappropriated retained earnings"],"$150,000.00")
        self.assertEqual(summary["Reconciled component"],"Yes")
        self.assertEqual(len([n for n,_ in view.groups if "Schedule L -" in n]),2)
        self.assertTrue(filter_groups(view.groups,"cash distributions"))
        self.assertTrue(any(code=="1120.RETURN_INCOMPLETE" for code,_,_ in view.diagnostics))
        self.assertTrue(any("irs.gov" in val for _,val in view.sources))

    def test_mismatch_visible(self):
        q=fixture()
        q["retained_earnings"]["distributions"]["cash"][0]["amount"]["amount"]="39999.99"
        view=build_display(run(q))
        self.assertEqual(dict(view.summary)["Reconciled component"],"No")
        message=next(msg for code,_,msg in view.diagnostics if code=="M2_RETAINED_EARNINGS_MISMATCH")
        self.assertIn("$0.01",message)
        self.assertIn("M2.8/L.closing.25",message)

    def test_modified_example_bytes_rejected(self):
        raw=(BASE/EXAMPLES[KEY]["file"]).read_bytes()
        with self.assertRaises(ExampleError):
            decode_example(KEY,raw+b" ")

    def test_filing_flag_rejected(self):
        result=run(fixture())
        result["can_file"]=True
        with self.assertRaises(ExampleError):
            build_display(result)
