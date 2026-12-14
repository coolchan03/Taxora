"""Independent synthetic controls for fixed allocations and linked outside basis."""
import copy
import unittest
import random
from fractions import Fraction
from taxora.individual_payroll import WorkpaperError, cents, digest, usd
from taxora.partnership_workpapers import (
    ALLOCATION_SCHEMA,BASIS_SCHEMA,SCOPE,BASIS_SCOPE,K_LINES,ORDINARY_FIELDS,
    CARRY_BOXES,DEBT,PERIODS,allocate,basis,_loss_share,
)

def money(n,source):
    return {"amount":str(n),"source_id":source,"reviewed":True}

def debts(o,closing=False):
    return {p:{k:money(({"A":(10000,4000),"B":(5000,8000)}[o][p=="closing"]) if k=="recourse" else 0,
                         "debt-"+o+"-"+p+"-"+k) for k in DEBT} for p in PERIODS}

def payment(i,owner,line,n):
    return {"allocation_id":"txn-"+str(i),"source_id":"bank-"+str(i),"date":"2025-12-31",
            "owner_id":owner,"line":line,"amount":str(n),"reviewed":True}

def fixture():
    ordinary=dict.fromkeys(ORDINARY_FIELDS,0)
    ordinary.update(gross_receipts=200000,cogs=40000,wages=30000,guaranteed_payments=20000,
                    other_deductible_expenses=60000,tax_depreciation=10000)
    k=dict.fromkeys(K_LINES,0)
    k.update({"1":40000,"2":-10000,"4a":18000,"4b":2000,"4c":20000,"5":1000,
              "6a":2000,"6b":1500,"8":-3000,"9a":5000,"10":-2000,"12":6000,
              "13A":1000,"18A":500,"18C":1000,"19A":21000,"19D":6000})
    return {"schema":ALLOCATION_SCHEMA,"tax_year":2025,"client_id":"partnership",
            "return_id":"1065-2025","revision_id":"issuer-rev1","scope":dict.fromkeys(SCOPE,True),
            "ordinary":{n:money(v,"ordinary-"+n) for n,v in ordinary.items()},
            "page1_line23":money(40000,"independent-page1"),
            "schedule_k":{n:money(v,"k-"+n) for n,v in k.items()},
            "owners":[{"owner_id":o,"allocation_units":w,"agreement_source_id":"agreement-"+o,
                       "reviewed":True,"liabilities":debts(o)} for o,w in (("A",60),("B",40))],
            "payments":[payment(1,"A","4a",18000),payment(2,"B","4b",2000),
                        payment(3,"A","19A",20000),payment(4,"B","19A",1000),
                        payment(5,"A","contribution",1000),payment(6,"B","contribution",2000)],
            "liability_controls":{p:{d:money((15000 if p=="opening" else 12000) if d=="recourse" else 0,
                                            "entity-"+p+"-"+d) for d in DEBT} for p in PERIODS},
            "contribution_control":money(3000,"entity-contributions"),"unhandled_items":[]}

def allocation(q=None):
    q=fixture() if q is None else q
    return allocate(q,digest(q))

def basis_fixture(partner="A",source=None):
    source=fixture() if source is None else source
    prior=[{"item_id":"prior-rent","box":"2","activity_id":"rent","character_id":"rental",
            "amount":"500","source_id":"prior-rent-source","reviewed":True},
           {"item_id":"prior-179","box":"12","activity_id":"business","character_id":"179",
            "amount":"1000","source_id":"prior-179-source","reviewed":True},
           {"item_id":"prior-nd","box":"18C","activity_id":"business","character_id":"nd",
            "amount":"100","source_id":"prior-nd-source","reviewed":True}]
    if partner=="B":prior=[]
    return {"schema":BASIS_SCHEMA,"tax_year":2025,"client_id":partner,
            "return_id":"1040-"+partner,"revision_id":"recipient-rev1",
            "issuer_id":"partnership","issuer_return_id":"1065-2025","issuer_revision_id":"issuer-rev1",
            "allocation":source,"allocation_digest":digest(source),"scope":dict.fromkeys(BASIS_SCOPE,True),
            "opening_year":2024,"opening_basis":money(1000 if partner=="A" else 50000,"outside-basis-2024"),
            "carryins":prior,"carryin_controls":{n:money(sum(int(i["amount"]) for i in prior if i["box"]==n),
                                                        "carry-control-"+n) for n in CARRY_BOXES}}

def run_basis(q=None):
    q=basis_fixture() if q is None else q
    return basis(q,digest(q))

class AllocationTests(unittest.TestCase):
    def test_income_and_separately_stated_amounts(self):
        r=allocation();self.assertTrue(r["component_reconciled"])
        a,b=(r["owners"][o]["box_candidates"] for o in ("A","B"))
        self.assertEqual(r["ordinary_income"]["page_1_line_23"],"40000.00")
        self.assertEqual([a["1"],b["1"],a["2"],b["2"]],["24000.00","16000.00","-6000.00","-4000.00"])
        self.assertEqual([a["6a"],a["6b"]],["1200.00","900.00"])
        self.assertEqual(a["12"],"3600.00")
    def test_actual_payments_and_liabilities_not_pro_rata(self):
        r=allocation();a,b=(r["owners"][o] for o in ("A","B"))
        self.assertEqual([a["box_candidates"]["4c"],b["box_candidates"]["4c"]],["18000.00","2000.00"])
        self.assertEqual([a["box_candidates"]["19A"],b["box_candidates"]["19A"]],["20000.00","1000.00"])
        self.assertEqual([a["box_candidates"]["19D"],b["box_candidates"]["19D"]],["6000.00","0.00"])
        self.assertEqual([a["cash_contributions"],b["cash_contributions"]],["1000.00","2000.00"])
    def test_line23_mismatch(self):
        q=fixture();q["page1_line23"]["amount"]="39999.99"
        r=allocation(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["1065.23"]["difference"],"0.01")
    def test_ordinary_recomputed_not_caller_total(self):
        q=fixture();q["ordinary"]["wages"]["amount"]="30001"
        r=allocation(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["K.1"]["difference"],"-1.00")
    def test_guaranteed_payment_control(self):
        q=fixture();q["payments"][0]["amount"]="17999"
        r=allocation(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["allocation.4c"]["difference"],"-1.00")

    def test_guaranteed_payment_total_is_derived_from_schedule_k_components(self):
        q=fixture()
        r=allocation(q)
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["controls"]["K.4c/4a+4b"]["calculated"],"20000.00")
        self.assertEqual(r["controls"]["K.4c/4a+4b"]["difference"],"0.00")
        self.assertEqual(r["controls"]["K.4c/page1.guaranteed_payments"]["difference"],"0.00")
        self.assertEqual(sum(cents(o["box_candidates"]["4c"]) for o in r["owners"].values()),2000000)

    def test_schedule_k_cannot_supply_independent_box_4c(self):
        q=fixture()
        q["schedule_k"]["4c"]=money(19000,"unsupported-independent-4c")
        r=allocation(q)
        self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["K.4c/4a+4b"]["difference"],"1000.00")
    def test_liability_control(self):
        q=fixture();q["liability_controls"]["closing"]["recourse"]["amount"]="12001"
        r=allocation(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["K1.closing.recourse"]["difference"],"-1.00")
    def test_deemed_distribution_control(self):
        q=fixture();q["schedule_k"]["19D"]["amount"]="3000"
        r=allocation(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["allocation.19D"]["difference"],"3000.00")
    def test_qualified_subset_at_cent_boundary(self):
        q=fixture();q["schedule_k"]["6a"]["amount"]="0.02";q["schedule_k"]["6b"]["amount"]="0.01"
        r=allocation(q);self.assertTrue(r["component_reconciled"])
        self.assertTrue(all(cents(o["box_candidates"]["6b"])<=cents(o["box_candidates"]["6a"]) for o in r["owners"].values()))
    def test_duplicate_transaction_and_bad_owner(self):
        for key in ("allocation_id","source_id"):
            q=fixture();q["payments"][1][key]=q["payments"][0][key]
            with self.subTest(key=key),self.assertRaises(WorkpaperError):allocation(q)
        q=fixture();q["payments"][0]["owner_id"]="unknown"
        with self.assertRaises(WorkpaperError):allocation(q)
    def test_bad_scope_and_weights(self):
        q=fixture();q["owners"][0]["allocation_units"]=True
        with self.assertRaises(WorkpaperError):allocation(q)
        for flag in SCOPE:
            q=fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):allocation(q)
    def test_single_or_duplicate_partner(self):
        q=fixture();q["owners"].pop()
        with self.assertRaises(WorkpaperError):allocation(q)
        q=fixture();q["owners"][1]["owner_id"]="A"
        with self.assertRaises(WorkpaperError):allocation(q)
    def test_bad_year_and_digest(self):
        q=fixture();h=digest(q);q["revision_id"]="rev2"
        with self.assertRaises(WorkpaperError):allocate(q,h)
        q=fixture();q["tax_year"]=2024
        with self.assertRaises(WorkpaperError):allocation(q)
    def test_malformed_amounts(self):
        for v in (1,1.5,True,"1.001","-1"):
            q=fixture();q["schedule_k"]["12"]["amount"]=v
            with self.subTest(v=v),self.assertRaises(WorkpaperError):allocation(q)
    def test_no_mutation_and_unhandled_visible(self):
        q=fixture();q["unhandled_items"]=[{"item_id":"20Z","source_id":"qbi-statement","reviewed":True}]
        before=copy.deepcopy(q);r=allocation(q)
        self.assertEqual(q,before);self.assertEqual(r,allocation(q))
        self.assertIn("1065.UNHANDLED_ITEMS",{d["code"] for d in r["diagnostics"]})
        self.assertFalse(r["can_file"])

class BasisTests(unittest.TestCase):
    def test_basis_gain_loss_and_prior_suspension(self):
        r=run_basis();self.assertTrue(r["component_reconciled"])
        p=r["part_i"];out=r["outputs"]
        self.assertEqual(p["4o"],"29100.00")
        self.assertEqual([p["7"],p["8a"],p["9a"],p["11a"]],["31100.00","-20000.00","-6000.00","5100.00"])
        self.assertEqual(r["part_ii"]["14"],"4400.00")
        self.assertEqual(out["basis_allowed_losses"],"4400.00")
        self.assertEqual(out["basis_suspended_losses"],"10300.00")
        self.assertEqual(out["outside_basis_end"],"0.00")
        self.assertEqual(out["guaranteed_payments_excluded_from_basis"],"18000.00")
    def test_debt_increase_and_positive_ending_basis(self):
        r=run_basis(basis_fixture("B"));p=r["part_i"];out=r["outputs"]
        self.assertEqual(p["3e"],"3000.00")
        self.assertEqual(p["9a"],"0.00")
        self.assertEqual(p["4o"],"19400.00")
        self.assertEqual(out["basis_allowed_losses"],"8800.00")
        self.assertEqual(out["outside_basis_end"],"64200.00")
    def test_distribution_gain_and_nd_carryforward(self):
        q=basis_fixture();q["opening_basis"]["amount"]="0"
        q["allocation"]["payments"][2]["amount"]="26000"
        q["allocation"]["schedule_k"]["19A"]["amount"]="27000"
        q["allocation_digest"]=digest(q["allocation"])
        r=run_basis(q);out=r["outputs"]
        self.assertEqual(r["part_i"]["11b"],"1900.00")
        self.assertEqual(out["nondeductible_suspended_carryout"],"700.00")
        self.assertEqual(out["basis_allowed_losses"],"0.00")
        self.assertEqual(out["basis_suspended_losses"],"14700.00")
    def test_loss_categories_and_character_conservation(self):
        r=run_basis();out=r["outputs"];detail=out["loss_items"]
        self.assertEqual(sum(cents(i["basis_reduction"]) for i in detail if i["box"]!="18C"),440000)
        for i in detail:
            self.assertEqual(cents(i["current"])+cents(i["prior"]),cents(i["basis_reduction"])+cents(i["suspended"]))
        self.assertTrue(any(i["activity_id"]=="rent" and i["character_id"]=="rental" for i in detail))
    def test_stale_source_digest(self):
        q=basis_fixture();q["allocation"]["revision_id"]="issuer-rev2";q["issuer_revision_id"]="issuer-rev2"
        with self.assertRaises(WorkpaperError):run_basis(q)
    def test_wrong_recipient_or_issuer(self):
        for key,value in (("client_id","unknown"),("issuer_id","other"),("issuer_return_id","wrong"),("issuer_revision_id","rev0")):
            q=basis_fixture();q[key]=value
            with self.subTest(key=key),self.assertRaises(WorkpaperError):run_basis(q)
    def test_unreconciled_or_unhandled_issuer_blocked(self):
        q=fixture();q["page1_line23"]["amount"]="39999"
        with self.assertRaises(WorkpaperError):run_basis(basis_fixture(source=q))
        q=fixture();q["unhandled_items"]=[{"item_id":"20Z","source_id":"statement","reviewed":True}]
        with self.assertRaises(WorkpaperError):run_basis(basis_fixture(source=q))
    def test_prior_mismatch_suppresses_calculation(self):
        q=basis_fixture();q["carryin_controls"]["2"]["amount"]="499.99"
        r=run_basis(q);self.assertFalse(r["component_reconciled"])
        self.assertIsNone(r["part_i"]);self.assertIsNone(r["part_ii"]);self.assertIsNone(r["outputs"])
        self.assertEqual(r["controls"]["prior.2"]["difference"],"0.01")
    def test_duplicate_prior_and_unreviewed_basis(self):
        q=basis_fixture();q["carryins"].append(copy.deepcopy(q["carryins"][0]))
        with self.assertRaises(WorkpaperError):run_basis(q)
        q=basis_fixture();q["opening_basis"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run_basis(q)
    def test_no_tax_capital_substitution_and_scope(self):
        for flag in BASIS_SCOPE:
            q=basis_fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):run_basis(q)
    def test_explicit_opening_year_and_carry_controls(self):
        q=basis_fixture();q["opening_year"]=2023
        with self.assertRaises(WorkpaperError):run_basis(q)
        q=basis_fixture();del q["carryin_controls"]["18C"]
        with self.assertRaises(WorkpaperError):run_basis(q)
    def test_filing_gates_and_no_mutation(self):
        q=basis_fixture();before=copy.deepcopy(q);r=run_basis(q)
        self.assertEqual(q,before);self.assertEqual(r,run_basis(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_loss_allocation_conservation_randomized(self):
        rng=random.Random(704)
        for _ in range(500):
            claims={str(i):rng.randrange(100000) for i in range(1+rng.randrange(8))}
            cap=rng.randrange(500000);total=sum(claims.values());allowed=_loss_share(cap,claims)
            self.assertEqual(sum(allowed.values()),min(cap,total))
            self.assertTrue(all(0<=allowed[k]<=claims[k] for k in claims))
            if 0<cap<total:self.assertTrue(all(abs(allowed[k]-Fraction(cap*claims[k],total))<1 for k in claims))

