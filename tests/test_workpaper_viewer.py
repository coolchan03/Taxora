import json,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from taxora.workpaper_viewer import EXAMPLES,decode_example,read_example,build_display,filter_groups,display_value,calculate_example,ExampleError
from taxora.individual_workpapers import run
from taxora.ui import TaxoraApp

BASE=Path(__file__).resolve().parent.parent/"examples"
class ViewerModelTests(unittest.TestCase):
    def test_manifest_complete(self):self.assertEqual(set(EXAMPLES),{"retiree","sales","employment","settlement","tax-refund","qbi-tax","child-refund","corporate-reconciliation","corporate-return-chain","scorp-allocation","shareholder-basis","partnership-allocation","partnership-basis","loss-limitations","excess-business-loss","individual-nol","linked-k1","linked-k1-basis-stock","linked-k1-basis-partner","linked-k1-loss-stock","linked-k1-loss-partner","linked-k1-nol-chain","linked-k1-income-portfolio","linked-k1-income-ordinary","linked-k1-tax-portfolio","linked-k1-tax-child","linked-k1-tax-nol"})
    def test_all_examples_read_and_run(self):
        for k in EXAMPLES:
            with self.subTest(example=k):
                d=calculate_example(BASE,k)
                self.assertTrue(d.groups);self.assertTrue(d.diagnostics);self.assertTrue(d.sources)
    def test_retirement_display(self):
        d=calculate_example(BASE,"retiree");m=dict(d.summary)
        self.assertEqual(m["Adjusted gross income"],"$43,780.00")
        self.assertEqual(m["Income before QBI (unfloored)"],"$20,030.00")
        self.assertTrue(any(name.startswith("Form 8606") for name,_ in d.groups))
        self.assertTrue(any(name.startswith("Pension Simplified") for name,_ in d.groups))
    def test_sales_display(self):
        d=calculate_example(BASE,"sales");self.assertEqual(dict(d.summary)["Itemized deduction"],"$21,228.92")
    def test_settlement_display(self):
        d=calculate_example(BASE,"settlement");self.assertEqual(dict(d.summary)["Refund"],"$1,250.00")
    def test_employment_display(self):
        d=calculate_example(BASE,"employment")
        self.assertEqual(dict(d.summary)["Self-employment tax"],"$2,095.48")
        self.assertTrue(any(name.startswith("Schedule SE") for name,_ in d.groups))
    def test_filter_casefold(self):
        d=calculate_example(BASE,"retiree")
        f=filter_groups(d.groups,"TAXABLE SOCIAL SECURITY")
        self.assertTrue(f);self.assertTrue(any("Taxable Social Security" in label for _,rows in f for _,label,_ in rows))
    def test_filter_group_name(self):
        d=calculate_example(BASE,"retiree");f=filter_groups(d.groups,"form 8606")
        self.assertEqual(len(f),1);self.assertTrue(len(f[0][1])>=5)
    def test_filter_empty(self):
        d=calculate_example(BASE,"sales");self.assertEqual(filter_groups(d.groups,"  "),d.groups)
        self.assertEqual(filter_groups(d.groups,"no-such-line"),())
    def test_changed_bytes_blocked(self):
        raw=(BASE/EXAMPLES["sales"]["file"]).read_bytes()
        with self.assertRaises(ExampleError):decode_example("sales",raw+b" ")
    def test_unknown_example(self):
        with self.assertRaises(ExampleError):read_example(BASE,"../client")
    def test_oversize(self):
        with self.assertRaises(ExampleError):decode_example("sales",b"x"*1048577)
    def test_reject_filing_enabled(self):
        r=run(read_example(BASE,"retiree"));r["can_file"]=True
        with self.assertRaises(ExampleError):build_display(r)
    def test_reject_missing_flags(self):
        r=run(read_example(BASE,"retiree"));del r["can_efile"]
        with self.assertRaises(ExampleError):build_display(r)
    def test_currency_and_ratio_formatting(self):
        self.assertEqual(display_value("-1234.50"),"-$1,234.50")
        self.assertEqual(display_value("0.123456789012345"),"0.123456789012345")
        self.assertEqual(display_value(None),"-")
        self.assertEqual(display_value(False),"No")
    def test_app_button_callback_reuses_existing(self):
        app=Mock();app._workpaper_viewer.raise_window.return_value=True
        with patch("taxora.workpaper_viewer.WorkpaperViewer") as f:
            TaxoraApp._open_workpaper_viewer(app);f.assert_not_called()
    def test_app_callback_creates_only_viewer(self):
        app=Mock();app._workpaper_viewer=None
        with patch("taxora.workpaper_viewer.WorkpaperViewer") as f:
            TaxoraApp._open_workpaper_viewer(app);f.assert_called_once_with(app.root)
            self.assertIs(app._workpaper_viewer,f.return_value)
