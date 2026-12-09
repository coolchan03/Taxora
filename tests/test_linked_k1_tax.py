"""Independent synthetic K-1 recipient tax and settlement continuity."""
import copy,unittest
from taxora.individual_payroll import WorkpaperError,digest,cents,usd
from taxora.linked_k1_tax import SCHEMA,SCOPE,calculate
from test_linked_k1_income import ordinary,portfolio,bind,income_review,repin as repin_income
from test_linked_basis import stock
from test_linked_k1 import refresh as refresh_inventory
from test_individual_deductions import req as deduction_fixture,person
from test_individual_regular_tax import fixture as tax_fixture,cap
from test_individual_settlement import fixture as settlement_fixture
from test_individual_credits import fixture as credit_fixture,dep
from test_individual_workpapers import envelope

def portfolio_only():
    inv=stock()["linked_k1"];issuer=inv["sources"][0]["allocation"]
    for v in issuer["schedule_k"].values():v["amount"]="0.00"
    issuer["page1_line22"]["amount"]="0.00";issuer["actual_payments"]=[]
    for k,v in {"4":"1500.00","5a":"3000.00","5b":"2250.00","16a":"750.00"}.items():
        issuer["schedule_k"][k]["amount"]=v
    refresh_inventory(inv)
    inc=income_review(inv,{"2a":"500","2b":"20600","3a":"1000","3b":"1600"},benefits="20000",expected_ss="3850")
    return bind(inv,inc,{"2a":"200","2b":"20000","3a":"100","3b":"400"})

def tax_env(link,settle=False,credit=False,*,deduction="15750.00",s1a="0"):
    inc=link["income_workpaper"];ident={k:link[k] for k in ("client_id","revision_id","filing_status")}
    loss=link["loss_nol_chain"] is not None
    agi="-313000.00" if loss else "26050.00"
    d=deduction_fixture(ident["filing_status"],agi,[person(link["linked_k1"]["owner_ids"][0])])
    d.update(ident)
    chain=envelope("income-and-deductions",{**copy.deepcopy(inc["records"]),"deductions":d})
    # 2025 single, taxable 10,300 with $1,000 eligible dividends at zero
    # capital-gain rate. Ordinary taxable income $9,300 => table $933.
    due="0.00" if loss else "933.00"
    t,p=tax_fixture(agi=agi,ded=deduction,s1a=s1a,capital=cap(qd="0" if loss else "1000",
                          div="0" if loss else "1600"),line16=due)
    t.update(ident);p.update(client_id=ident["client_id"],filing_status=ident["filing_status"])
    records={"income_chain":chain,"tax":t,"qbi_prior":p}
    if settle:
        pay=inc["records"]["payroll"]
        # Synthetic reviewed estimate; not an automatically created payment.
        values={"16":cents(due),"25a":0,"26_estimated":100000}
        if credit and not loss:values["19"]=cents(due)
        sc,si,_=settlement_fixture(pay,values=values)
        records.update(settlement_current=sc,settlement_inventory=si)
    env=envelope("income-tax-settlement" if settle else "income-regular-tax",records)
    if credit:
        c=credit_fixture([dep()] if not loss else [],agi=agi,tax=due,earned="0",ctc=due)
        c.update(ident);c["filers"][0]["owner_id"]=link["linked_k1"]["owner_ids"][0]
        env=envelope("child-credits-settlement",{"credits":c,"tax_settlement":env})
    return env

def fixture(kind="portfolio",route="tax"):
    link=portfolio_only() if kind=="portfolio" else ordinary()
    env=tax_env(link,settle=route in ("settlement","credits"),credit=route=="credits")
    return {"schema":SCHEMA,"tax_year":2025,**{k:link[k] for k in ("client_id","return_id","revision_id","filing_status")},
            "scope":dict.fromkeys(SCOPE,True),"linked_income":link,"linked_income_digest":digest(link),
            "individual_tax":env,"individual_tax_digest":digest(env)}

def repin(q):
    q["linked_income_digest"]=digest(q["linked_income"])
    env=q["individual_tax"]
    if env["workpaper"]=="child-credits-settlement":
        inner=env["records"]["tax_settlement"]
    else:inner=env
    chain=inner["records"]["income_chain"]
    chain["trusted"]={k:digest(v) for k,v in chain["records"].items()}
    inner["trusted"]={k:digest(v) for k,v in inner["records"].items()}
    env["trusted"]={k:digest(v) for k,v in env["records"].items()}
    q["individual_tax_digest"]=digest(env)
    return q

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class LinkedTaxTests(unittest.TestCase):
    def test_portfolio_regular_tax(self):
        r=run();self.assertTrue(r["component_reconciled"])
        l=r["1040_line_candidates"]
        self.assertEqual((l["11a"],l["12e"],l["15"],l["16"]),("26050.00","15750.00","10300.00","933.00"))
        self.assertEqual(r["stage_reconciliation"],dict.fromkeys(("linked_income","individual_tax","cross_controls"),True))
    def test_portfolio_settlement(self):
        r=run(fixture(route="settlement"));l=r["1040_line_candidates"]
        self.assertEqual((l["24"],l["26"],l["35a"],l["37"]),("933.00","1000.00","67.00","0.00"))
    def test_child_credit_bound_to_settlement(self):
        r=run(fixture(route="credits"));l=r["1040_line_candidates"]
        self.assertEqual((l["19"],l["24"],l["28"],l["35a"]),("933.00","0.00","0.00","1000.00"))
        self.assertEqual(r["individual_tax_result"]["schema"],"taxora/child-credits-and-settlement-workpaper/4")
    def test_nol_tax_and_refund(self):
        for route in ("tax","settlement","credits"):
            with self.subTest(route=route):
                r=run(fixture("ordinary",route))
                self.assertTrue(r["component_reconciled"])
                self.assertEqual(r["1040_line_candidates"]["16"],"0.00")
                self.assertEqual(r["controls"]["172.standard_or_itemized"]["difference"],"0.00")
                self.assertEqual(r["linked_income_result"]["loss_nol_result"]["summary"]["total_carryout_candidate"],"350000.00")
    def test_scope_required(self):
        for k in SCOPE:
            q=fixture();q["scope"][k]=False
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)
    def test_stale_outer_or_inner(self):
        q=fixture();h=digest(q);q["revision_id"]="wrong"
        with self.assertRaises(WorkpaperError):calculate(q,h)
        q=fixture();q["individual_tax"]["records"]["tax"]["agi"]="1"
        with self.assertRaises(WorkpaperError):run(q)
    def test_return_identity(self):
        q=fixture();q["return_id"]="other"
        with self.assertRaises(WorkpaperError):run(q)
    def test_exact_income_not_merely_equal_dollars(self):
        q=fixture();e=q["individual_tax"]["records"]["income_chain"]["records"]["income"]
        e["income_lines"][0]["source_document_id"]="different-document"
        with self.assertRaisesRegex(WorkpaperError,"exact linked income"):run(repin(q))
    def test_portfolio_mode_unhandled_activity_rejected(self):
        q=fixture();link=portfolio();q["linked_income"]=link
        q.update({k:link[k] for k in ("client_id","return_id","revision_id","filing_status")})
        q["individual_tax"]=tax_env(link)
        with self.assertRaisesRegex(WorkpaperError,"cannot omit"):run(repin(q))
    def test_issuer_statement_rejected(self):
        q=fixture();link=q["linked_income"]
        link["linked_k1"]["sources"][0]["statement_refs"]=["statement-review"]
        repin_income(link)
        with self.assertRaisesRegex(WorkpaperError,"Unresolved issuer"):run(repin(q))
    def test_mismatch_stops_downstream(self):
        q=fixture();q["linked_income"]["non_k1_portfolio"]["2b"]["amount"]="19999.99"
        r=run(repin(q));self.assertFalse(r["component_reconciled"])
        self.assertIsNone(r["individual_tax_result"]);self.assertIsNone(r["1040_line_candidates"])
        self.assertFalse(r["stage_reconciliation"]["individual_tax"])
    def test_nol_deduction_drift_detected(self):
        q=fixture("ordinary")
        # Same AGI; elect a different valid standard deduction by review of age.
        d=q["individual_tax"]["records"]["income_chain"]["records"]["deductions"]
        d["people"][0]["birth_date"]="1950-01-01"
        t=q["individual_tax"]["records"]["tax"];t["selected_deduction"]="17750";t["schedule1a"]="6000"
        t["controls"]["income_before_qbi"]="-336750"
        r=run(repin(q));self.assertFalse(r["component_reconciled"])
        self.assertIsNone(r["individual_tax_result"])
        self.assertEqual(r["controls"]["172.standard_or_itemized"]["difference"],"-2000.00")
        self.assertEqual(r["controls"]["172.no_schedule1a"]["difference"],"-6000.00")
    def test_no_mutation_or_filing(self):
        q=fixture(route="credits");old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
