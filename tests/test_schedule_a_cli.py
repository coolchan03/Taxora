import copy,io,json,unittest
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
from taxora.individual_workpapers import run,SCHEMA,TARGETS
from taxora.individual_payroll import digest,WorkpaperError
from taxora.individual_schedule_a import VERSION as A_VERSION
from taxora.optional_sales_tax import VERSION as SALES_VERSION,PACKAGE,calculate as sales_calc
from taxora.coverage import coverage,registry
from taxora import __main__ as cli
from test_individual_schedule_a import fixture as a_fixture,expense
from test_optional_sales_tax import fixture as sales_fixture
from test_individual_deductions import req as deduction_fixture

def envelope(name,records):
    return dict(schema=SCHEMA,tax_year=2025,workpaper=name,records=records,
                trusted={k:digest(v) for k,v in records.items()})
def combined():
    s=sales_fixture()
    a,p=a_fixture(expenses=[expense("sales_table","1228.92",doc="sales:worksheet"),
                            expense("real_estate","20000")],election="sales_table")
    d=deduction_fixture("single","100000")
    d["standard"].update(method="itemized",itemized_allowed="21228.92")
    return dict(sales=s,current=a,prior=p,deductions=d)
class Routes(unittest.TestCase):
    def test_all_targets(self):
        self.assertEqual(len(TARGETS),18)
        d=combined()
        for name in ("schedule-a","itemized-and-standard","optional-sales-tax","sales-and-schedule-a","sales-itemized-and-standard"):
            with self.subTest(name=name):
                r=run(envelope(name,{k:d[k] for k in TARGETS[name]}))
                self.assertFalse(r["can_finalize"]);self.assertFalse(r["can_file"]);self.assertFalse(r["can_efile"])
    def test_full_flow(self):
        r=run(envelope("sales-itemized-and-standard",combined()))
        self.assertEqual(r["return_line_candidates"]["1040.12e"],"21228.92")
        self.assertEqual(r["income_before_qbi_unfloored"],"78771.08")
        self.assertFalse(r["schedule_a"]["line18_election_candidate"])
    def test_invalid_sales_amount(self):
        d=combined();d["sales"]["local_rates"][0]["percent"]="1"
        with self.assertRaises(WorkpaperError):run(envelope("sales-itemized-and-standard",d))
    def test_invalid_deduction_total(self):
        d=combined();d["deductions"]["standard"]["itemized_allowed"]="21000"
        with self.assertRaises(WorkpaperError):run(envelope("sales-itemized-and-standard",d))
    def test_stale_source(self):
        q=envelope("sales-itemized-and-standard",combined());q["records"]["current"]["revision_id"]="new"
        with self.assertRaises(WorkpaperError):run(q)
    def test_unexpected_sources(self):
        d=combined()
        with self.assertRaises(WorkpaperError):run(envelope("optional-sales-tax",d))
    def test_table_digest_guard(self):
        q=sales_fixture();old=PACKAGE["tables"]["TX"][0][0]
        try:
            PACKAGE["tables"]["TX"][0][0]=old+1
            with self.assertRaises(WorkpaperError):sales_calc(q,digest(q))
        finally:PACKAGE["tables"]["TX"][0][0]=old
    def test_cli_full_flow(self):
        q=envelope("sales-itemized-and-standard",combined())
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=q),redirect_stdout(out):
            code=cli.main(["--individual-workpaper","synthetic.json"])
        self.assertEqual(code,0)
        r=json.loads(out.getvalue());self.assertEqual(r["schedule_a"]["line_candidates"]["17"],"21228.92")
    def test_cli_reject_mismatch(self):
        d=combined();d["deductions"]["standard"]["itemized_allowed"]="1"
        with patch.object(cli,"_json_file",return_value=envelope("sales-itemized-and-standard",d)),redirect_stderr(io.StringIO()):
            self.assertEqual(cli.main(["--individual-workpaper","synthetic.json"]),1)
class Registry(unittest.TestCase):
    def test_exact_new_entries(self):
        targets=(("Schedule-A","schedule",A_VERSION),("optional-sales-tax","worksheet",SALES_VERSION),
            ("Schedule-1-A","schedule","2025.US.1040.deductions.1"),("individual-deductions","worksheet","2025.US.1040.deductions.1"),
            ("1040-settlement","worksheet","2025.US.1040.settlement.1"))
        for f,t,v in targets:
            r=coverage(2025,"US",f,item_type=t)
            self.assertEqual(r["package"],v);self.assertFalse(r["return_complete"])
            self.assertEqual(r["calculation"],"partial")
    def test_no_year_fallback(self):
        for year in (2024,2026):
            self.assertEqual(coverage(year,"US","Schedule-A",item_type="schedule")["calculation"],"unsupported")
    def test_no_complete_return(self):
        self.assertEqual(coverage(2025,"US","1040")["calculation"],"unsupported")
        self.assertFalse(any(r["return_complete"] for r in registry()["entries"]))
