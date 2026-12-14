"""Reviewed synthetic issuer-to-individual loss and NOL continuity."""
import copy,unittest
from taxora.individual_payroll import digest,WorkpaperError
from taxora.linked_k1_nol import SCHEMA,SCOPE,calculate
from test_linked_basis import stock,refresh as refresh_basis,refresh_stock
from test_linked_k1 import refresh as refresh_inventory
from test_linked_k1_loss import SCHEMA as LINK_SCHEMA,SCOPE as LINK_SCOPE
from test_loss_limitations import activity,with_activities,refresh as refresh_loss,m
from test_excess_business_loss import simple as ebl_fixture
from test_individual_nol import fixture as nol_fixture,refresh as refresh_nol

def fixture():
    b=stock();inventory=b["linked_k1"];issuer=inventory["sources"][0]["allocation"]
    # One ordinary business loss, no other K-1 amounts or loan activity.
    for v in issuer["schedule_k"].values():v["amount"]="0.00"
    issuer["schedule_k"]["1"]["amount"]="-1000000.00";issuer["page1_line22"]["amount"]="-1000000.00"
    issuer["actual_payments"]=[]
    refresh_inventory(inventory)
    sb=b["basis"];sb["opening_stock_basis"]["amount"]="380000.00";sb["loan"]=None
    sb["nondeductible_expenses"]["amount"]="0.00"
    sb["loss_items"]=sb["loss_items"][:1]
    sb["loss_items"][0]["current"]["amount"]="400000.00"
    sb["loss_items"][0]["carryin"]["amount"]="10000.00"
    refresh_stock(sb);refresh_basis(b)
    a=activity("business","schedule_e_k1_ordinary","nonpassive",-410000,30000,0,0,capacity=350000)
    a["issuer_id"]=b["issuer_id"]
    loss=with_activities(a,magi=0)
    identity={k:inventory[k] for k in ("client_id","return_id","revision_id")}
    loss.update(identity)
    link={"schema":LINK_SCHEMA,"tax_year":2025,**identity,"scope":dict.fromkeys(LINK_SCOPE,True),
          "linked_k1":inventory,"linked_k1_digest":digest(inventory),
          "basis_reviews":[{"request":b,"digest":digest(b)}],
          "activity_links":[{"owner_id":b["client_id"],"issuer_id":b["issuer_id"],"box":"1",
                              "activity_id":"business","source_id":"ordinary-activity-review","reviewed":True}],
          "loss_review":loss,"loss_review_digest":digest(loss)}
    e=ebl_fixture(-1);e.update(identity,loss_workpaper=loss,loss_digest=digest(loss))
    e["activity_classifications"]=[{"activity_id":"business","trade_or_business":True,
                                    "source_id":"reviewed-business-classification","reviewed":True}]
    for v in e["line_controls"].values():v["amount"]="0.00"
    e["line_controls"]["5"]["amount"]="-350000.00"
    n=nol_fixture(base=-328750,prior_rows=(),deduction=0)
    n.update(identity,form461=e)
    n["capital"].update(client_id=identity["client_id"],source_revision_id=identity["revision_id"],
                        short_current="0",long_current="0",short_carryin="0",long_carryin="0")
    n["prior_vintages"]["client_id"]=identity["client_id"]
    n["current_vintages"].update(client_id=identity["client_id"],source_revision_id=identity["revision_id"])
    for k,v in n["formation"].items():
        if k not in ("agi","standard_or_itemized","nonbusiness_deductions"):v["amount"]="0.00"
    n["formation"]["nonbusiness_deductions"]["amount"]="15750.00"
    for k in ("schedule_d_net","form1040_line7a"):n["controls"][k]["amount"]="0.00"
    n["controls"]["schedule1_line8p"]["amount"]="37000.00"
    refresh_nol(n)
    return {"schema":SCHEMA,"tax_year":2025,**identity,"scope":dict.fromkeys(SCOPE,True),
            "linked_loss":link,"linked_loss_digest":digest(link),
            "nol_review":n,"nol_review_digest":digest(n)}

def refresh(q):
    q["linked_loss_digest"]=digest(q["linked_loss"])
    refresh_nol(q["nol_review"])
    q["nol_review_digest"]=digest(q["nol_review"])
    return q

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class LinkedNOLChainTests(unittest.TestCase):
    def test_exact_loss_sequence_and_nol(self):
        r=run();self.assertTrue(r["component_reconciled"])
        self.assertEqual(r["stage_reconciliation"],dict.fromkeys(("linked_activity","form461","form172"),True))
        self.assertEqual(r["summary"],{"basis_suspended":"30000.00","at_risk_suspended":"30000.00",
                         "passive_suspended":"0.00","activity_net_reportable_candidate":"-350000.00",
                         "excess_business_loss":"37000.00","ordinary_new_nol":"313000.00",
                         "total_carryout_candidate":"350000.00"})
        self.assertFalse(r["form172_result"]["outputs"]["next_year_candidate"]["reviewed"])
    def test_stale_embedded_activity_rejected(self):
        q=fixture();e=q["nol_review"]["form461"]
        e["loss_workpaper"]=copy.deepcopy(e["loss_workpaper"])
        e["loss_workpaper"]["passive_magi"]["amount"]="1.00"
        e["loss_digest"]=digest(e["loss_workpaper"])
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_mismatched_status_rejected(self):
        q=fixture();q["nol_review"]["filing_status"]="mfs"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_activity_mismatch_stops_downstream(self):
        q=fixture();loss=q["linked_loss"]["loss_review"]
        loss["activities"][0]["basis_suspended"]["amount"]="0.00";refresh_loss(loss)
        h=digest(loss);q["linked_loss"]["loss_review_digest"]=h
        q["nol_review"]["form461"]["loss_digest"]=h
        r=run(refresh(q))
        self.assertFalse(r["component_reconciled"]);self.assertIsNone(r["summary"])
        self.assertIsNone(r["form461_result"]);self.assertIsNone(r["form172_result"])
    def test_form461_control_mismatch_stops_nol(self):
        q=fixture();q["nol_review"]["form461"]["line_controls"]["5"]["amount"]="-349999.99"
        r=run(refresh(q));self.assertTrue(r["stage_reconciliation"]["linked_activity"])
        self.assertFalse(r["stage_reconciliation"]["form461"]);self.assertIsNone(r["form172_result"])
        self.assertIsNone(r["summary"])
    def test_nol_control_mismatch_stops_carryout(self):
        q=fixture();q["nol_review"]["controls"]["schedule1_line8p"]["amount"]="36999.99"
        r=run(refresh(q));self.assertTrue(r["stage_reconciliation"]["form461"])
        self.assertFalse(r["stage_reconciliation"]["form172"]);self.assertIsNone(r["summary"])
        self.assertIsNone(r["form172_result"]["outputs"])
    def test_all_scope_flags_and_digests(self):
        for k in SCOPE:
            q=fixture();q["scope"][k]=False
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)
        for k in ("linked_loss_digest","nol_review_digest"):
            q=fixture();q[k]="0"*64
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)
    def test_unchanged_inputs_and_filing_disabled(self):
        q=fixture();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
