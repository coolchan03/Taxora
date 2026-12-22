import unittest,copy,io,json
from contextlib import redirect_stdout,redirect_stderr
from unittest.mock import patch
from taxora.individual_workpapers import run,SCHEMA,TARGETS
from taxora.individual_payroll import digest,WorkpaperError,cents
from taxora.individual_income import VERSION as INCOME_VERSION
from taxora.individual_retirement import VERSION as RET_VERSION
from taxora import __main__ as cli
from taxora.coverage import coverage,registry
from test_individual_retirement_income import (income_fixture,ret_fixture,dist,bal,pension,ipins,ir)
from test_individual_deductions import req as deduction_fixture,person
from test_individual_schedule_a import fixture as schedule_a_fixture,expense
from test_optional_sales_tax import fixture as sales_fixture

INCOME_KEYS=("income","retirement","retirement_prior","payroll")
def envelope(name,records):
    return dict(schema=SCHEMA,tax_year=2025,workpaper=name,records=records,trusted={k:digest(v) for k,v in records.items()})
def inc_records():
    t=income_fixture(vals={"2b":"20000"},expected_ss="2500")
    return dict(zip(INCOME_KEYS,t))
def retiree():
    ret=ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000","1000")],bs=[bal("80000")],
                    ps=[pension(gross="12000",wh="500")])
    t=income_fixture(ret=ret,vals={"2a":"1000","2b":"2000","3a":"500","3b":"1000"},benefits="20000",withhold="1000",expected_ss="11980")
    d=deduction_fixture("single","43780",people=[person(birth="1950-01-01")])
    d["client_id"]="demo"
    return {**dict(zip(INCOME_KEYS,t)),"deductions":d}
def itemized():
    data=retiree()
    a,p=schedule_a_fixture("43780",expenses=[expense("state_income","20000"),expense("cash_charity60","5000")])
    a["client_id"]=p["client_id"]="demo"
    data["deductions"]["standard"].update(method="itemized",itemized_allowed="25000")
    return dict(data,current=a,prior=p)
def sales_itemized():
    data=retiree()
    s=sales_fixture(agi="43780")
    s["client_id"]="demo"
    # $668 TX base for $40-50k income, * 0.32 = $213.76 local.
    a,p=schedule_a_fixture("43780",expenses=[expense("sales_table","881.76",doc="sales:worksheet"),
        expense("real_estate","20000")],election="sales_table")
    a["client_id"]=p["client_id"]="demo"
    data["deductions"]["standard"].update(method="itemized",itemized_allowed="20881.76")
    return dict(data,current=a,prior=p,sales=s)

class Admission(unittest.TestCase):
    def reject(self,name,r):
        with self.assertRaises(WorkpaperError):run(envelope(name,r))
    def test_retirement_route(self):
        r=inc_records()
        o=run(envelope("retirement",{"retirement":r["retirement"],"retirement_prior":r["retirement_prior"]}))
        self.assertEqual(o["version"],RET_VERSION);self.assertFalse(o["can_file"])
    def test_income_route(self):
        r=run(envelope("income",inc_records()))
        self.assertEqual(r["1040_line_candidates"]["11a"],"22500.00")
    def test_standard_senior_chain(self):
        r=run(envelope("income-and-deductions",retiree()))
        self.assertEqual(r["income"]["1040_line_candidates"]["11a"],"43780.00")
        self.assertEqual(r["return_line_candidates"]["1040.12e"],"17750.00")
        self.assertEqual(r["return_line_candidates"]["1040.13b"],"6000.00")
        self.assertEqual(r["income_before_qbi_unfloored"],"20030.00")
    def test_itemized_chain(self):
        r=run(envelope("income-itemized-and-standard",itemized()))
        self.assertEqual(r["return_line_candidates"]["1040.12e"],"25000.00")
        self.assertEqual(r["income_before_qbi_unfloored"],"12780.00")
    def test_sales_itemized_chain(self):
        r=run(envelope("income-sales-itemized-and-standard",sales_itemized()))
        self.assertEqual(r["sales_tax"]["schedule_a_line5a_candidate"],"881.76")
        self.assertEqual(r["return_line_candidates"]["1040.12e"],"20881.76")
        self.assertEqual(r["income_before_qbi_unfloored"],"16898.24")
    def test_itemized_requires_actual_schedule_a(self):
        d=retiree();d["deductions"]["standard"].update(method="itemized",itemized_allowed="123456")
        self.reject("income-and-deductions",d)
    def test_wrong_owner_deduction(self):
        d=retiree();d["deductions"]["people"][0]["owner_id"]="someone-else"
        self.reject("income-and-deductions",d)
    def test_wrong_income_revision(self):
        d=retiree();d["income"]["revision_id"]="other";self.reject("income-and-deductions",d)
    def test_wrong_schedule_a_agi(self):
        d=itemized();d["current"]["agi"]=d["current"]["magi"]="43781"
        self.reject("income-itemized-and-standard",d)
    def test_wrong_sales_agi(self):
        d=sales_itemized();d["sales"]["agi"]="43781"
        self.reject("income-sales-itemized-and-standard",d)
    def test_wrong_itemized_election(self):
        d=itemized();d["deductions"]["standard"]["method"]="standard"
        self.reject("income-itemized-and-standard",d)
    def test_deduction_owner_check_composed(self):
        d=itemized();d["deductions"]["people"][0]["owner_id"]="other"
        self.reject("income-itemized-and-standard",d)
    def test_tamper(self):
        q=envelope("income-and-deductions",retiree());q["records"]["deductions"]["agi"]="1"
        with self.assertRaises(WorkpaperError):run(q)
    def test_all_nofiling(self):
        for name,records in (("income",inc_records()),("income-and-deductions",retiree()),
          ("income-itemized-and-standard",itemized()),("income-sales-itemized-and-standard",sales_itemized())):
            r=run(envelope(name,records));self.assertTrue(all(r[k] is False for k in ("can_finalize","can_file","can_efile")))
    def test_duplicate_retirement_source_in_income(self):
        d=retiree();d["income"]["income_lines"][0]["source_document_id"]="dist:traditional_cash:p1"
        self.reject("income-and-deductions",d)
    def test_duplicate_payroll_as_ssa(self):
        from test_individual_payroll import req,w
        t=income_fixture(pay=req(ws=[w("ss1","p1","employer","100","100")]))
        self.reject("income",dict(zip(INCOME_KEYS,t)))
    def test_circular_income_control(self):
        d=retiree();d["income"]["controls"]["source_document_id"]="retcontrol:p1"
        self.reject("income-and-deductions",d)
    def test_mfs_forced_itemized(self):
        t=income_fixture(status="mfs",expected_ss="8500")
        d=deduction_fixture("mfs","8500");d["client_id"]="demo";d["standard"]["mfs_spouse_itemizes"]=True
        self.reject("income-and-deductions",dict(zip(INCOME_KEYS,t),deductions=d))
    def test_cli_retiree(self):
        q=envelope("income-and-deductions",retiree());out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=q),redirect_stdout(out):
            code=cli.main(["--individual-workpaper","retiree.json"])
        self.assertEqual(code,0);self.assertEqual(json.loads(out.getvalue())["income_before_qbi_unfloored"],"20030.00")
    def test_cli_reject(self):
        q=envelope("income-and-deductions",retiree());q["records"]["income"]["scope_reviewed"]=False
        out=io.StringIO()
        with patch.object(cli,"_json_file",return_value=q),redirect_stdout(out),redirect_stderr(io.StringIO()):
            code=cli.main(["--individual-workpaper","retiree.json"])
        self.assertNotEqual(code,0);self.assertFalse(out.getvalue())
    def test_registry_exact(self):
        for name,kind,v in (("8606","schedule",RET_VERSION),("retirement-income","worksheet",RET_VERSION),
          ("simplified-pension","worksheet",RET_VERSION),("social-security-benefits","worksheet",INCOME_VERSION),
          ("individual-income","worksheet",INCOME_VERSION)):
            self.assertEqual(coverage(2025,"US",name,item_type=kind)["package"],v)
            self.assertEqual(coverage(2026,"US",name,item_type=kind)["calculation"],"unsupported")
        self.assertEqual(coverage(2025,"US","1040")["calculation"],"unsupported")
        self.assertEqual(len([r for r in registry()["entries"] if r["calculation"]=="partial"]),76)  # 56 for 2025 plus 11 tax year 2024 and 5 tax year 2026 packages, plus 4 unverified 2025 form packages (8867, 5472, 8858, 8938)
