"""Form 461 regression: linked prior losses, tax thresholds, capital and source controls."""
import copy
import unittest
from taxora.individual_payroll import WorkpaperError,digest
from taxora.excess_business_loss import SCHEMA,SCOPE,calculate,review_record
from taxora.diagnostics import DiagnosticError
from test_loss_limitations import activity,with_activities,fixture as loss_fixture,m

def additional(key,kind,n,business=True):
    return {"item_id":key,"source_id":"source-"+key,"kind":kind,"amount":str(n),
            "trade_or_business":business,"reviewed":True}

def fixture():
    loss=with_activities(activity("A","schedule_c","nonpassive",-600000,0,0,0),
                         activity("B","schedule_e_k1_ordinary","nonpassive",100000,0,0,0))
    return {"schema":SCHEMA,"tax_year":2025,"client_id":loss["client_id"],"return_id":loss["return_id"],
            "revision_id":loss["revision_id"],"filing_status":loss["filing_status"],"scope":dict.fromkeys(SCOPE,True),
            "loss_workpaper":loss,"loss_digest":digest(loss),
            "activity_classifications":[{"activity_id":a["activity_id"],"trade_or_business":True,
                "source_id":"business-review-"+a["activity_id"],"reviewed":True} for a in loss["activities"]],
            "capital":{"overall_net_capital_gain_loss":m(40000,"overall-capital"),
                       "business_net_capital_gain_loss":m(60000,"business-capital")},
            "additional_items":[additional("4797","ordinary_form4797",-20000),
                additional("royalty","supplemental_other",50000,False),additional("nonbusiness","supplemental_other",-15000,False),
                additional("other-income","other_business_income",10000),additional("se-adjustment","other_business_deduction",-5000)],
            "line_controls":{k:m(n,"return-line-"+k) for k,n in
                             {"2":-600000,"3":40000,"4":-20000,"5":135000,"6":0,"8":5000}.items()},
            "nonbusiness_gain_control":m(50000,"nonbusiness-gain-control"),
            "nonbusiness_loss_control":m(15000,"nonbusiness-loss-control")}

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class ReviewRecord(unittest.TestCase):
    def test_review_record(self):
        q=fixture();r=review_record({"questionnaire":q,"source_digest":digest(q)})
        self.assertEqual(r["schema"],"taxora/excess-business-loss-workpaper/1")
    def test_review_record_rejects_extra_fields(self):
        q=fixture()
        with self.assertRaises(DiagnosticError):
            review_record({"questionnaire":q,"source_digest":digest(q),"extra":True})

def simple(loss_amount,status="single"):
    q=fixture()
    loss=with_activities(activity("A","schedule_c","nonpassive",loss_amount,0,0,0),status=status)
    q.update(loss_workpaper=loss,loss_digest=digest(loss),filing_status=status,
             activity_classifications=q["activity_classifications"][:1],additional_items=[])
    for k in q["capital"]:q["capital"][k]["amount"]="0"
    for k,v in q["line_controls"].items():v["amount"]=str(loss_amount if k=="2" else 0)
    q["nonbusiness_gain_control"]["amount"]="0";q["nonbusiness_loss_control"]["amount"]="0"
    return q

class ExcessBusinessLossTests(unittest.TestCase):
    def test_linked_461_lines_and_nol(self):
        r=run();self.assertTrue(r["component_reconciled"]);l=r["line_candidates"];o=r["outputs"]
        self.assertEqual(l,{"1":None,"2":"-600000.00","3":"40000.00","4":"-20000.00","5":"135000.00",
           "6":"0.00","7":None,"8":"5000.00","9":"-440000.00","10":"50000.00","11":"15000.00",
           "12":"35000.00","13":"-35000.00","14":"-475000.00","15":"313000.00","16":"-162000.00"})
        self.assertEqual(o["excess_business_loss"],"162000.00")
        self.assertEqual(o["schedule1_line8p_candidate"],"162000.00")
        self.assertEqual(o["net_business_income_loss_after_461"],"-313000.00")
        self.assertEqual(o["nol_carryover_candidate"]["first_carryover_tax_year"],2026)
        self.assertFalse(o["nol_carryover_candidate"]["current_year_deduction_authorized"])
    def test_joint_threshold_and_individual_line_trigger(self):
        q=fixture();q["filing_status"]="mfj";q["loss_workpaper"]["filing_status"]="mfj"
        q["loss_digest"]=digest(q["loss_workpaper"])
        o=run(q)["outputs"]
        self.assertEqual(o["threshold"],"626000.00");self.assertEqual(o["excess_business_loss"],"0.00")
        self.assertEqual(o["filing_triggers"],["part_i_line_2_loss_exceeds_156500"])
    def test_threshold_exact_cents_and_statuses(self):
        for status,threshold in (("single",313000),("mfj",626000),("mfs",313000),("hoh",313000),("qss",313000)):
            with self.subTest(status=status):
                self.assertEqual(run(simple(-threshold,status))["outputs"]["excess_business_loss"],"0.00")
                self.assertEqual(run(simple(-threshold-1,status))["outputs"]["excess_business_loss"],"1.00")
    def test_line_trigger_strict_boundary(self):
        self.assertFalse(run(simple(-156500))["outputs"]["form461_required_candidate"])
        self.assertTrue(run(simple(-156501))["outputs"]["form461_required_candidate"])
        self.assertEqual(run(simple(-156501))["outputs"]["excess_business_loss"],"0.00")
    def test_net_capital_gains_limited_to_business(self):
        q=fixture();q["capital"]["business_net_capital_gain_loss"]["amount"]="15000"
        q["nonbusiness_gain_control"]["amount"]="75000"
        r=run(q);self.assertEqual(r["outputs"]["capital_gain_included"],"15000.00")
        self.assertEqual(r["line_candidates"]["14"],"-500000.00")
        self.assertEqual(r["outputs"]["excess_business_loss"],"187000.00")
    def test_nonbusiness_capital_gains_excluded(self):
        q=fixture();q["capital"]["business_net_capital_gain_loss"]["amount"]="-20000"
        q["nonbusiness_gain_control"]["amount"]="90000"
        r=run(q);self.assertEqual(r["outputs"]["capital_gain_included"],"0.00")
        self.assertEqual(r["line_candidates"]["14"],"-515000.00")
    def test_capital_losses_removed_from_business_loss(self):
        for status,reported in (("single","-3000"),("mfs","-1500")):
            q=simple(-400000,status)
            q["capital"]["overall_net_capital_gain_loss"]["amount"]="-20000"
            q["capital"]["business_net_capital_gain_loss"]["amount"]="-5000"
            q["line_controls"]["3"]["amount"]=reported
            q["nonbusiness_loss_control"]["amount"]=reported[1:]
            r=run(q);self.assertEqual(r["line_candidates"]["14"],"-400000.00")
            self.assertEqual(r["outputs"]["excess_business_loss"],"87000.00")
    def test_small_capital_loss_not_expanded(self):
        q=simple(-400000);q["capital"]["overall_net_capital_gain_loss"]["amount"]="-200"
        q["line_controls"]["3"]["amount"]="-200";q["nonbusiness_loss_control"]["amount"]="200"
        self.assertEqual(run(q)["line_candidates"]["14"],"-400000.00")
    def test_prior_stage_recomputed_not_reapplied(self):
        q=simple(-1);loss=loss_fixture()
        q["loss_workpaper"]=loss;q["loss_digest"]=digest(loss)
        q["activity_classifications"]=[{"activity_id":a["activity_id"],"trade_or_business":True,
             "source_id":"business-review-"+a["activity_id"],"reviewed":True} for a in loss["activities"]]
        q["line_controls"]["2"]["amount"]="-2000";q["line_controls"]["5"]["amount"]="-15000"
        r=run(q);self.assertEqual(r["line_candidates"]["14"],"-17000.00")
        self.assertEqual(r["outputs"]["prior_stage_suspensions"],{"basis_suspended":"6000.00",
            "at_risk_suspended":"13000.00","passive_suspended":"3000.00"})
        self.assertEqual(r["outputs"]["excess_business_loss"],"0.00")
    def test_nonbusiness_activity_excluded(self):
        q=fixture();q["activity_classifications"][1]["trade_or_business"]=False
        q["nonbusiness_gain_control"]["amount"]="150000"
        self.assertEqual(run(q)["line_candidates"]["14"],"-575000.00")
    def test_source_mismatch_suppresses_all_outputs(self):
        for field in ("2","3","4","5","6","8"):
            q=fixture();q["line_controls"][field]["amount"]="1"
            with self.subTest(field=field):
                r=run(q);self.assertFalse(r["component_reconciled"])
                self.assertIsNone(r["outputs"]);self.assertIsNone(r["line_candidates"])
        q=fixture();q["nonbusiness_loss_control"]["amount"]="14999.99"
        r=run(q);self.assertFalse(r["component_reconciled"])
        self.assertEqual(r["controls"]["461.11"]["difference"],"0.01")
    def test_stale_or_unreconciled_prior_blocked(self):
        q=fixture();q["loss_workpaper"]["passive_magi"]["amount"]="1"
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["loss_workpaper"]["controls"]["basis_suspended"]["amount"]="1"
        q["loss_digest"]=digest(q["loss_workpaper"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_wrong_identity_status_or_revision(self):
        for k,v in (("client_id","other"),("return_id","other"),("revision_id","other"),("filing_status","mfj")):
            q=fixture();q[k]=v
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)

    def test_refusals_carry_form_461_diagnostics(self):
        q=fixture();q["filing_status"]="unsupported"
        with self.assertRaises(DiagnosticError) as ctx:run(q)
        self.assertEqual(ctx.exception.diagnostic.form,"Form 461")
        self.assertEqual(ctx.exception.diagnostic.line,"filing status")
    def test_review_scope_and_invalid_money(self):
        for flag in SCOPE:
            q=fixture();q["scope"][flag]=False
            with self.subTest(flag=flag),self.assertRaises(WorkpaperError):run(q)
        for v in (1,True,1.5,"1.001"):
            q=fixture();q["capital"]["business_net_capital_gain_loss"]["amount"]=v
            with self.subTest(v=v),self.assertRaises(WorkpaperError):run(q)
    def test_missing_or_duplicate_business_classifications(self):
        q=fixture();q["activity_classifications"].pop()
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["activity_classifications"].append(copy.deepcopy(q["activity_classifications"][0]))
        with self.assertRaises(WorkpaperError):run(q)
    def test_additional_item_duplication_and_invalid_sign(self):
        q=fixture();q["additional_items"][1]["source_id"]=q["additional_items"][0]["source_id"]
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["additional_items"][0]["source_id"]=q["loss_workpaper"]["activities"][0]["net_before_basis"]["source_id"]
        with self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["additional_items"][-1]["amount"]="5000"
        with self.assertRaises(WorkpaperError):run(q)
    def test_employee_nol_qbi_and_farming_sources_rejected(self):
        for kind in ("employee_wages","section172","section199a"):
            q=fixture();q["additional_items"].append(additional("bad",kind,1))
            with self.subTest(kind=kind),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["loss_workpaper"]["activities"][0]["reporting"]="schedule_f"
        q["loss_digest"]=digest(q["loss_workpaper"])
        with self.assertRaises(WorkpaperError):run(q)
    def test_deterministic_no_mutation_and_filing_disabled(self):
        q=fixture();old=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,old);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))
        h=digest(q);q["additional_items"].reverse()
        with self.assertRaises(WorkpaperError):calculate(q,h)

