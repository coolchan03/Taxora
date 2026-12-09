import unittest,io,json
from unittest.mock import patch
from contextlib import redirect_stdout,redirect_stderr
from taxora.individual_workpapers import run,SCHEMA,TARGETS
from taxora.individual_payroll import digest,WorkpaperError
from taxora.diagnostics import DiagnosticError
from taxora.individual_credits import VERSION
from taxora.coverage import coverage,registry
from taxora import __main__ as cli
from test_individual_credits import dep,fixture as credits_fixture
from test_individual_regular_tax import fixture as tax_fixture
from test_individual_retirement_income import income_fixture,ret_fixture
from test_individual_payroll import req as payroll_fixture,w
from test_individual_deductions import req as deduction_fixture
from test_individual_settlement import fixture as settlement_fixture

def env(name,records):
    return dict(schema=SCHEMA,tax_year=2025,workpaper=name,records=records,trusted={k:digest(v) for k,v in records.items()})

def child_refund_example():
    status="hoh"
    p=payroll_fixture(status,ws=[w("w1","p1","e1","30000","30000")])
    i,r,rp,p=income_fixture(ret=ret_fixture(status),pay=p,status=status,vals={"1z":"30000"},benefits="0")
    d=deduction_fixture(status,"30000");d["client_id"]="demo"
    inc=env("income-and-deductions",dict(income=i,retirement=r,retirement_prior=rp,payroll=p,deductions=d))
    q,prior=tax_fixture(agi="30000",ded="23625",status=status,line16="638")
    current,inventory,_=settlement_fixture(p,values={"16":63800,"19":63800,"25a":100000,"28":156200})
    tax=env("income-tax-settlement",dict(income_chain=inc,tax=q,qbi_prior=prior,
        settlement_current=current,settlement_inventory=inventory))
    c=credits_fixture([dep()],status=status,agi="30000",tax="638",earned="30000",wh="2295",ctc="638",actc="1562")
    return env("child-credits-settlement",dict(credits=c,tax_settlement=tax))

class CreditRoutes(unittest.TestCase):
    def test_route_count(self):self.assertEqual(len(TARGETS),18)
    def test_independent(self):
        q=credits_fixture([dep()],ctc="2200")
        self.assertEqual(run(env("child-credits",{"credits":q}))["return_line_candidates"]["1040.19"],"2200.00")
    def test_child_refund(self):
        r=run(child_refund_example());l=r["1040_line_candidates"]
        self.assertEqual((l["16"],l["19"],l["28"],l["35a"]),("638.00","638.00","1562.00","2562.00"))
        self.assertFalse(r["can_file"])
    def test_wrong_tax_scope(self):
        q=child_refund_example();q["records"]["tax_settlement"]["workpaper"]="regular-tax"
        q["trusted"]["tax_settlement"]=digest(q["records"]["tax_settlement"])
        with self.assertRaises(WorkpaperError):run(q)

    def test_dispatch_refusal_has_form_diagnostic(self):
        q=child_refund_example();q["schema"]="wrong"
        with self.assertRaises(DiagnosticError) as ctx:run(q)
        self.assertEqual(ctx.exception.diagnostic.form,"Form 1040")
    def test_wrong_earned_income(self):
        q=child_refund_example();q["records"]["credits"]["earned_income"]="29000"
        q["trusted"]["credits"]=digest(q["records"]["credits"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_ss_credit(self):
        q=child_refund_example();q["records"]["credits"]["excess_ss_credit"]="1000"
        q["trusted"]["credits"]=digest(q["records"]["credits"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_cli_credit(self):
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=child_refund_example()),redirect_stdout(out):
            code=cli.main(["--individual-workpaper","synthetic.json"])
        self.assertEqual(code,0);self.assertEqual(json.loads(out.getvalue())["1040_line_candidates"]["35a"],"2562.00")
    def test_registry(self):
        for name,kind in (("8812","schedule"),("child-dependent-credits","worksheet")):
            r=coverage(2025,"US",name,item_type=kind)
            self.assertEqual(r["package"],VERSION);self.assertFalse(r["return_complete"])
            self.assertEqual(coverage(2026,"US",name,item_type=kind)["calculation"],"unsupported")
        self.assertEqual(len([r for r in registry()["entries"] if r["calculation"]=="partial"]),63)
    def test_viewer_credit(self):
        from taxora.workpaper_viewer import build_display
        d=build_display(run(child_refund_example()));m=dict(d.summary)
        self.assertEqual(m["Child/dependent credit"],"$638.00")
        self.assertEqual(m["Additional child tax credit"],"$1,562.00")
        self.assertEqual(m["Refund"],"$2,562.00")
