"""CLI, display and reviewed-package workflow integration."""
import contextlib,io,json,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from taxora.__main__ import main
from taxora.coverage import coverage,registry
from taxora.individual_payroll import digest
from taxora.workpaper_viewer import EXAMPLES,calculate_example,build_display,filter_groups,calculate_reviewed_display,WorkpaperViewer,ExampleError
from test_linked_k1_income import portfolio,ordinary,run,repin
from test_linked_k1_nol import fixture as chain_fixture,refresh as chain_refresh,run as chain_run
BASE=Path(__file__).resolve().parents[1]/"examples"
PORT="linked-k1-income-portfolio";LOSS="linked-k1-income-ordinary"
class LinkedIncomeIntegration(unittest.TestCase):
    def cli(self,args):
        o,e=io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(o),contextlib.redirect_stderr(e):code=main(args)
        return code,o.getvalue(),e.getvalue()
    def test_both_cli_routes_and_modes(self):
        for key,mode,agi in ((PORT,"portfolio","26050.00"),(LOSS,"ordinary_loss_nol","-313000.00")):
            x=EXAMPLES[key]
            for flag in ("--linked-k1-income","--reviewed-package"):
                with self.subTest(key=key,flag=flag):
                    c,o,e=self.cli([flag,str(BASE/x["file"]),"--review-digest",x["review_digest"]])
                    self.assertEqual(c,0,e);self.assertEqual(e,"")
                    r=json.loads(o);self.assertTrue(r["component_reconciled"])
                    self.assertEqual(r["mode"],mode)
                    self.assertEqual(r["income_result"]["1040_line_candidates"]["11a"],agi)
    def test_digest_required_and_stale_digest(self):
        for flag in ("--linked-k1-income","--reviewed-package"):
            for tail in ([],["--review-digest","0"*64]):
                c,o,e=self.cli([flag,str(BASE/EXAMPLES[PORT]["file"]),*tail])
                self.assertEqual(c,1);self.assertEqual(o,"");self.assertIn("digest",e.lower())
    def test_portfolio_and_ordinary_viewers(self):
        d=calculate_example(BASE,PORT);s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"Yes")
        self.assertEqual(s["Adjusted gross income"],"$26,050.00")
        self.assertEqual(s["Taxable Social Security"],"$3,850.00")
        self.assertTrue(filter_groups(d.groups,"Portfolio amounts from K-1"))
        d=calculate_example(BASE,LOSS);s=dict(d.summary)
        self.assertEqual(s["Adjusted gross income"],"-$313,000.00")
        self.assertTrue(filter_groups(d.groups,"Schedule 1 - Linked loss and NOL"))
    def test_portfolio_mismatch_hides_income(self):
        q=portfolio();q["non_k1_portfolio"]["2b"]["amount"]="19999.99"
        d=build_display(run(q));s=dict(d.summary)
        self.assertEqual(s["Reconciled component"],"No");self.assertNotIn("Adjusted gross income",s)
        self.assertFalse(filter_groups(d.groups,"Form 1040 - Income and AGI"))
        self.assertTrue(any(c=="K1.1040_SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
    def test_nested_diagnostics_survive_failed_chain(self):
        q=chain_fixture();q["nol_review"]["controls"]["schedule1_line8p"]["amount"]="36999.99"
        d=build_display(chain_run(chain_refresh(q)))
        self.assertNotIn("Total NOL carryout candidate",dict(d.summary))
        self.assertTrue(any(c=="172.SOURCE_MISMATCH" and "$0.01" in m for c,_,m in d.diagnostics))
        self.assertTrue(any("172" in k or "172" in v for k,v in d.sources))
    def test_nested_filing_gates_even_when_hidden(self):
        q=chain_fixture();q["nol_review"]["controls"]["schedule1_line8p"]["amount"]="36999.99"
        r=chain_run(chain_refresh(q));self.assertFalse(r["component_reconciled"])
        r["form172_result"]["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
        r=run(ordinary());r["income_result"]["can_finalize"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_external_display_integrity_not_approval(self):
        for key in (PORT,LOSS,"retiree","linked-k1-nol-chain"):
            x=EXAMPLES[key];p=BASE/x["file"];raw=p.read_bytes();h=digest(json.loads(raw))
            d=calculate_reviewed_display(p,h)
            self.assertIn(("Imported canonical request SHA-256",h),d.sources)
            self.assertTrue(any(c=="PACKAGE.INTEGRITY_ONLY" for c,_,_ in d.diagnostics))
            self.assertEqual(p.read_bytes(),raw)
    def test_cancelled_open_unchanged(self):
        v=Mock(closed=False,pending=None)
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value=""):
            WorkpaperViewer.open_reviewed(v)
        v._start_calculation.assert_not_called()
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value="a.json"),patch("taxora.workpaper_viewer.simpledialog.askstring",return_value=None):
            WorkpaperViewer.open_reviewed(v)
        v._start_calculation.assert_not_called()
    def test_open_requires_expected_digest(self):
        v=Mock(closed=False,pending=None)
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value="a.json"),patch("taxora.workpaper_viewer.simpledialog.askstring",return_value="wrong"):
            WorkpaperViewer.open_reviewed(v)
        v._start_calculation.assert_not_called();v.status.set.assert_called()
        x=EXAMPLES[PORT]
        with patch("taxora.workpaper_viewer.filedialog.askopenfilename",return_value=str(BASE/x["file"])),patch("taxora.workpaper_viewer.simpledialog.askstring",return_value=x["review_digest"]):
            WorkpaperViewer.open_reviewed(v)
        compute,mode=v._start_calculation.call_args.args
        self.assertEqual(mode,"external");self.assertEqual(dict(compute().summary)["Adjusted gross income"],"$26,050.00")
    def test_busy_open_does_not_show_dialog(self):
        for closed,pending in ((True,None),(False,"after-id")):
            v=Mock(closed=closed,pending=pending)
            with patch("taxora.workpaper_viewer.filedialog.askopenfilename") as f:
                WorkpaperViewer.open_reviewed(v);f.assert_not_called()
    def test_clear_display(self):
        v=Mock(closed=False,pending=None)
        WorkpaperViewer.clear_results(v)
        v._clear_display.assert_called_once();v.summary.set.assert_called_once_with("No calculation selected.")
    def test_coverage_scoped(self):
        n="linked-k1-income-review"
        self.assertEqual(coverage(2025,"US",n,item_type="worksheet")["calculation"],"partial")
        self.assertFalse(coverage(2025,"US",n,item_type="worksheet")["return_complete"])
        self.assertEqual(coverage(2024,"US",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US-TX",n,item_type="worksheet")["calculation"],"unsupported")
        self.assertEqual(sum(r["calculation"]=="partial" for r in registry()["entries"]),62)
