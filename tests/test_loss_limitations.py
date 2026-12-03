"""Ordinary activity loss ordering, separate suspensions, and passive allocation."""
import copy
import unittest
import random
from fractions import Fraction
from taxora.individual_payroll import WorkpaperError,digest,cents,usd
from taxora.loss_limitations import SCHEMA,SCOPE,CONTROLS,calculate,_share

def m(n,source):
    return {"amount":str(n),"source_id":source,"reviewed":True}

def activity(key,report,cls,before,bs,ar,pal,capacity=None,prior_active=None):
    risk={"method":"not_required","source_id":key+"-risk-review","reviewed":True,
          "opening_adjusted_basis":None,"increases":None,"decreases":None,"capacity_control":None}
    if capacity is not None:
        risk.update(method="simplified",opening_adjusted_basis=m(capacity,key+"-opening-basis"),
                    increases=m(100,key+"-risk-inc"),decreases=m(100,key+"-risk-dec"),
                    capacity_control=m(capacity,key+"-risk-control"))
    return {"activity_id":key,"issuer_id":"entity-"+key,"reporting":report,"passive_class":cls,
            "prior_active_participation":cls=="active_rental" if prior_active is None else prior_active,
            "classification_source_id":key+"-classification","reviewed":True,
            "net_before_basis":m(before,key+"-before"),"basis_suspended":m(bs,key+"-basis-carryout"),
            "net_after_basis_control":m(before+bs,key+"-after-control"),
            "at_risk_carryin":m(ar,key+"-ar-carryin"),"passive_carryin":m(pal,key+"-pal-carryin"),
            "at_risk":risk}

def refresh(q):
    c={k:0 for k in CONTROLS}
    for a in q["activities"]:
        for k in ("net_before_basis","basis_suspended","at_risk_carryin","passive_carryin"):
            c[k]+=cents(a[k]["amount"],signed=k=="net_before_basis")
        n=cents(a["net_before_basis"]["amount"],signed=True)+cents(a["basis_suspended"]["amount"])
        a["net_after_basis_control"]["amount"]=usd(n)
        c["net_after_basis"]+=n
    q["controls"]={k:m(usd(n),"control-"+k) for k,n in c.items()}
    return q

def fixture():
    return refresh({"schema":SCHEMA,"tax_year":2025,"client_id":"taxpayer","return_id":"1040-2025",
        "revision_id":"revision-1","scope":dict.fromkeys(SCOPE,True),"filing_status":"single",
        "mfs_lived_apart_all_year":False,"passive_magi":m(120000,"reviewed-magi"),
        "activities":[activity("A","schedule_e_k1_rental","active_rental",-30000,5000,3000,2000,18000),
                      activity("B","schedule_e_k1_ordinary","other_passive",-10000,0,0,2000,8000),
                      activity("C","schedule_e_k1_ordinary","other_passive",12000,0,0,3000),
                      activity("D","schedule_c","nonpassive",-4000,1000,0,0,2000),
                      activity("E","schedule_e_rental","active_rental",3000,0,0,0)]})

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

def with_activities(*activities,magi=0,status="single",apart=False):
    q=fixture();q.update(activities=list(activities),passive_magi=m(magi,"reviewed-magi"),
                         filing_status=status,mfs_lived_apart_all_year=apart)
    return refresh(q)

class LossLimitationsTests(unittest.TestCase):
    def test_linked_three_stage_reconciliation(self):
        r=run();s=r["summary"];a=r["activities"]
        self.assertTrue(r["component_reconciled"])
        self.assertEqual(s["basis_suspended"],"6000.00")
        self.assertEqual(s["at_risk_suspended"],"13000.00")
        self.assertEqual(s["passive_suspended"],"3000.00")
        self.assertEqual(s["net_reportable_candidate"],"-17000.00")
        self.assertEqual(s["special_rental_allowance"],"15000.00")
        self.assertEqual(s["passive_losses_allowed"],"30000.00")
        self.assertEqual([a["A"][k] for k in ("net_after_basis","net_after_at_risk","passive_suspended","net_reportable_candidate")],
                         ["-25000.00","-18000.00","1000.00","-19000.00"])
        self.assertEqual(a["B"]["passive_suspended"],"2000.00")
        self.assertEqual(a["D"]["net_reportable_candidate"],"-2000.00")
    def test_form6198_simplified_and_signed_loss(self):
        f=run()["activities"]["A"]["form6198"]
        self.assertEqual(f,{"5":"-28000.00","6":"18000.00","7":"100.00","8":"18100.00","9":"100.00",
                            "10a":"18000.00","10b":"18000.00","20":"18000.00","21":"-18000.00"})
    def test_form8582_lines_and_allocation(self):
        r=run()["form8582"];f=r["line_candidates"]
        expected={"1a":"3000.00","1b":"-18000.00","1c":"-2000.00","1d":"-17000.00",
                  "2a":"12000.00","2b":"-8000.00","2c":"-5000.00","2d":"-1000.00","3":"-18000.00",
                  "4":"17000.00","5":"150000.00","6":"120000.00","7":"30000.00","8":"15000.00",
                  "9":"15000.00","10":"15000.00","11":"30000.00"}
        self.assertEqual(f,expected)
        self.assertEqual(r["part_vi"]["A"]["remaining"],"5000.00")
        self.assertEqual(r["part_vii"]["B"]["suspended"],"2000.00")
        self.assertEqual(r["part_viii"]["A"]["allowed"],"19000.00")
        self.assertEqual(r["part_iv"]["A"]["e"],"-20000.00")
    def test_special_allowance_boundary(self):
        for magi,expected in ((-1000,"25000.00"),(100000,"25000.00"),(120000,"15000.00"),
                              (149999.99,"0.00"),(149999.98,"0.01"),(150000,"0.00"),(200000,"0.00")):
            q=with_activities(activity("A","schedule_e_rental","active_rental",-40000,0,0,0),
                              magi=str(magi))
            with self.subTest(magi=magi):
                self.assertEqual(run(q)["summary"]["special_rental_allowance"],expected)
    def test_mfs_lived_apart_and_together(self):
        a=activity("A","schedule_e_rental","active_rental",-30000,0,0,0)
        for apart,magi,expected in ((True,50000,"12500.00"),(True,60000,"7500.00"),
                                  (True,75000,"0.00"),(False,0,"0.00")):
            q=with_activities(a,status="mfs",apart=apart,magi=magi);r=run(q)
            self.assertEqual(r["summary"]["special_rental_allowance"],expected)
            self.assertEqual(r["activities"]["A"]["class"],"active_rental" if apart else "other_passive")
    def test_special_allowance_limited_by_net_rental_and_total_loss(self):
        a=activity("A","schedule_e_rental","active_rental",-30000,0,0,0)
        b=activity("B","schedule_e_rental","active_rental",20000,0,0,0)
        c=activity("C","schedule_e_k1_ordinary","other_passive",7000,0,0,0)
        r=run(with_activities(a,b,c))
        self.assertEqual(r["summary"]["special_rental_allowance"],"3000.00")
        self.assertEqual(r["summary"]["passive_suspended"],"0.00")
    def test_no_special_for_other_passive(self):
        r=run(with_activities(activity("A","schedule_e_k1_ordinary","other_passive",-20000,0,0,0)))
        self.assertEqual(r["summary"]["special_rental_allowance"],"0.00")
        self.assertEqual(r["activities"]["A"]["passive_suspended"],"20000.00")
    def test_positive_passive_income_releases_prior(self):
        r=run(with_activities(activity("A","schedule_e_k1_ordinary","other_passive",10000,0,0,5000)))
        self.assertEqual(r["activities"]["A"]["net_reportable_candidate"],"5000.00")
        self.assertEqual(r["summary"]["passive_losses_allowed"],"5000.00")
        self.assertIsNone(r["form8582"]["line_candidates"]["11"])
    def test_current_profit_releases_at_risk_prior(self):
        a=activity("A","schedule_e_k1_ordinary","other_passive",10000,0,4000,0,0)
        r=run(with_activities(a))
        self.assertEqual(r["activities"]["A"]["net_after_at_risk"],"6000.00")
        self.assertEqual(r["activities"]["A"]["at_risk_suspended"],"0.00")
        self.assertIsNone(r["activities"]["A"]["form6198"]["21"])
    def test_net_at_risk_loss_after_profit_releases_partial(self):
        a=activity("A","schedule_c","nonpassive",1000,0,5000,0,2000)
        r=run(with_activities(a));d=r["activities"]["A"]
        self.assertEqual(d["net_reportable_candidate"],"-2000.00")
        self.assertEqual(d["at_risk_suspended"],"2000.00")
        self.assertFalse(r["form8582"]["passive_activity_present"])
    def test_zero_risk_does_not_release_loss(self):
        r=run(with_activities(activity("A","schedule_c","nonpassive",-10,0,0,0,0)))
        self.assertEqual(r["activities"]["A"]["net_after_at_risk"],"0.00")
        self.assertEqual(r["activities"]["A"]["at_risk_suspended"],"10.00")
    def test_allocation_part_vi_then_vii_conserves_cents(self):
        q=with_activities(activity("A","schedule_e_rental","active_rental",-10,0,0,0),
                          activity("B","schedule_e_rental","active_rental",-20,0,0,0),
                          activity("C","schedule_e_k1_ordinary","other_passive",-30,0,0,0),
                          activity("D","schedule_e_k1_ordinary","other_passive",5,0,0,0),
                          magi="149950.02")
        r=run(q)
        self.assertEqual(r["summary"]["special_rental_allowance"],"24.99")
        self.assertEqual(r["summary"]["passive_suspended"],"30.01")
        self.assertEqual(sum(cents(v["special_allowance_allocated"]) for v in r["activities"].values()),2499)
        self.assertEqual(sum(cents(v["passive_suspended"]) for v in r["activities"].values()),3001)
    def test_independent_controls_fail_closed(self):
        for change in ("global","basis","risk"):
            q=fixture()
            if change=="global":q["controls"]["passive_carryin"]["amount"]="6999.99"
            elif change=="basis":q["activities"][0]["net_after_basis_control"]["amount"]="-24999.99"
            else:q["activities"][0]["at_risk"]["capacity_control"]["amount"]="17999.99"
            r=run(q)
            with self.subTest(change=change):
                self.assertFalse(r["component_reconciled"]);self.assertFalse(r["activities"])
                self.assertIsNone(r["summary"]);self.assertIsNone(r["form8582"])
                self.assertIn("LOSS.SOURCE_MISMATCH",{d["code"] for d in r["diagnostics"]})
    def test_negative_at_risk_blocks_recapture(self):
        q=fixture();q["activities"][0]["at_risk"]["decreases"]["amount"]="20000"
        with self.assertRaises(WorkpaperError):run(q)
    def test_risk_bypass_rejects_prior_or_inconsistent_inputs(self):
        q=fixture();q["activities"][0]["at_risk"]["method"]="not_required"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activities"][2]["at_risk"]["increases"]=m(1,"hidden-risk")
        with self.assertRaises(WorkpaperError):run(q)
    def test_basis_limit_cannot_exceed_net_loss(self):
        q=fixture();q["activities"][0]["basis_suspended"]["amount"]="30001"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_duplicate_activity_and_cross_stage_claim_source(self):
        q=fixture();q["activities"][1]["activity_id"]="A"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activities"][0]["passive_carryin"]["source_id"]=q["activities"][0]["at_risk_carryin"]["source_id"]
        with self.assertRaises(WorkpaperError):run(q)
    def test_former_passive_and_changed_active_class_rejected(self):
        q=fixture();q["activities"][0]["prior_active_participation"]=False
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activities"][0]["passive_class"]="nonpassive";q["activities"][0]["prior_active_participation"]=False
        with self.assertRaises(WorkpaperError):run(q)
    def test_active_rental_must_be_real_estate(self):
        q=fixture();q["activities"][0]["reporting"]="schedule_c"
        with self.assertRaises(WorkpaperError):run(q)
    def test_scope_and_filing_status_review(self):
        for flag in SCOPE:
            q=fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["mfs_lived_apart_all_year"]=True
        with self.assertRaises(WorkpaperError):run(q)
    def test_invalid_money_unreviewed_and_missing(self):
        for v in (True,1.5,None,"0.001"):
            q=fixture();q["activities"][0]["basis_suspended"]["amount"]=v
            with self.subTest(v=v),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activities"][0]["passive_carryin"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();del q["controls"]["passive_carryin"]
        with self.assertRaises(WorkpaperError):run(q)
    def test_stale_digest_and_wrong_year(self):
        q=fixture();h=digest(q);q["revision_id"]="revision-2"
        with self.assertRaises(WorkpaperError):calculate(q,h)
        q=fixture();q["tax_year"]=2024
        with self.assertRaises(WorkpaperError):run(q)
    def test_no_mutation_order_independence_and_gates(self):
        q=fixture();before=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,before);self.assertEqual(r,run(q))
        q["activities"].reverse();r2=run(q)
        self.assertEqual(r["activities"],r2["activities"]);self.assertEqual(r["summary"],r2["summary"])
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
    def test_randomized_conservation(self):
        rng=random.Random(469)
        for _ in range(500):
            claims={str(i):rng.randrange(100000) for i in range(1+rng.randrange(10))}
            den=sum(claims.values());target=rng.randrange(den+1);out=_share(target,claims)
            self.assertEqual(sum(out.values()),target)
            self.assertTrue(all(0<=out[k]<=claims[k] for k in claims))
            if den:self.assertTrue(all(abs(out[k]-Fraction(target*claims[k],den))<1 for k in claims))

