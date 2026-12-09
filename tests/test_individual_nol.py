import copy
import unittest
from taxora.individual_payroll import WorkpaperError,digest
from taxora.individual_nol import SCHEMA,SCOPE,calculate,review_record
from taxora.diagnostics import DiagnosticError
from test_excess_business_loss import fixture as ebl_fixture
from test_loss_limitations import m

def refresh(q):
    for k in ("form461","capital","prior_vintages","current_vintages","formation"):
        q[k+"_digest"]=digest(q[k])
    return q

def vintage(y,n):
    return {"origin_year":y,"amount":str(n),"source_document_id":"prior-nol-"+str(y),"reviewed":True}

def fixture(base=-195750,prior_rows=(),deduction=0):
    e=ebl_fixture()
    identity={k:e[k] for k in ("client_id","filing_status")}
    prior_rows=list(prior_rows)
    cap={**identity,"short_current":"-20000","long_current":"60000","short_carryin":"0","long_carryin":"0",
         "source_document_id":"capital-2025","source_revision_id":e["revision_id"],"scope_reviewed":True}
    prior={"schema":"taxora/reviewed-nol-carryout/1","tax_year":2024,"client_id":e["client_id"],
           "taxpayer_kind":"individual","vintages":copy.deepcopy(prior_rows),"source_revision_id":"prior-2024","reviewed":True}
    current={"client_id":e["client_id"],"taxpayer_kind":"individual","taxable_before_nol":str(base),
             "modified_income_before_nol":str(max(0,base)),"reported_carryin":str(sum(int(v["amount"]) for v in prior_rows)),
             "vintages":copy.deepcopy(prior_rows),"source_revision_id":e["revision_id"],"scope_reviewed":True}
    agi=base+15750-deduction
    f={k:m(v,"formation-"+k) for k,v in {"agi":agi,"standard_or_itemized":15750,"nonbusiness_capital_losses":20000,
        "nonbusiness_capital_gains":0,"nonbusiness_deductions":30750,"nonbusiness_income":50000,
        "business_capital_losses":0,"business_capital_gains":60000}.items()}
    controls={k:m(v,"independent-"+k) for k,v in {"schedule_d_net":40000,"form1040_line7a":40000,
        "schedule1_line8a":-deduction,"schedule1_line8p":162000,"taxable_before_nol":base,"agi_after_nol_and_461":agi}.items()}
    q={"schema":SCHEMA,"tax_year":2025,"client_id":e["client_id"],"return_id":e["return_id"],
       "revision_id":e["revision_id"],"filing_status":e["filing_status"],"scope":dict.fromkeys(SCOPE,True),
       "form461":e,"capital":cap,"prior_vintages":prior,"current_vintages":current,"formation":f,"controls":controls}
    return refresh(q)

def run(q=None):
    q=fixture() if q is None else q
    return calculate(q,digest(q))

class NOLTests(unittest.TestCase):
    def test_review_record(self):
        q=fixture();r=review_record({"questionnaire":q,"source_digest":digest(q)})
        self.assertEqual(r["schema"],"taxora/individual-nol-workpaper/1")
    def test_review_record_rejects_extra_fields(self):
        q=fixture()
        with self.assertRaises(WorkpaperError):
            review_record({"questionnaire":q,"source_digest":digest(q),"extra":True})
    def test_current_ordinary_and_ebl(self):
        r=run(); self.assertTrue(r["component_reconciled"]);o=r["outputs"];l=r["line_candidates"]
        self.assertEqual(l["1"],"-195750.00");self.assertEqual(l["22"],"20000.00")
        self.assertEqual(l["24"],"-175750.00");self.assertEqual(o["ordinary_new_nol"],"175750.00")
        self.assertEqual(o["current_origin_nol_candidate"],"337750.00")
        self.assertEqual(o["carryover_worksheet"],{"1":"-175750.00","2":"0.00","3":"-162000.00","4":"-337750.00"})
        self.assertEqual(o["total_carryout_candidate"],"337750.00")
        self.assertEqual(o["next_year_candidate"]["vintages"][0]["origin_year"],2025)
        self.assertFalse(o["next_year_candidate"]["reviewed"])
    def test_80_percent_cap_and_fifo(self):
        r=run(fixture(100000,[vintage(2021,30000),vintage(2022,70000)],80000));o=r["outputs"]
        self.assertEqual(o["prior_nol_deduction"],"80000.00")
        self.assertEqual(o["used_by_vintage"],{"2021":"30000.00","2022":"50000.00"})
        self.assertEqual(o["prior_remaining_vintages"][0]["amount"],"20000.00")
        self.assertEqual(o["ordinary_new_nol"],"0.00");self.assertEqual(o["total_carryout_candidate"],"182000.00")
        self.assertEqual(o["schedule1_line8a_candidate"],"-80000.00")
        self.assertEqual(o["taxable_after_prior_nol_unfloored"],"20000.00")
    def test_pre2018_first(self):
        r=run(fixture(100000,[vintage(2017,10000),vintage(2021,100000)],82000));o=r["outputs"]
        self.assertEqual(o["used_by_vintage"],{"2017":"10000.00","2021":"72000.00"})
        self.assertEqual(o["total_carryout_candidate"],"190000.00")
    def test_zero_base_preserves_prior(self):
        r=run(fixture(0,[vintage(2021,10000)],0));o=r["outputs"]
        self.assertEqual(o["prior_nol_deduction"],"0.00");self.assertEqual(o["total_carryout_candidate"],"172000.00")
    def test_prior_loss_not_consumed_in_loss_year(self):
        r=run(fixture(-195750,[vintage(2021,5000)],0));o=r["outputs"]
        self.assertEqual(o["total_carryout_candidate"],"342750.00")
        self.assertEqual(o["prior_remaining_vintages"][0]["amount"],"5000.00")
    def test_prior_approval_and_vintage_reconciliation(self):
        q=fixture(100000,[vintage(2021,30000)],30000)
        q["prior_vintages"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=fixture(100000,[vintage(2021,30000)],30000)
        q["current_vintages"]["vintages"][0]["amount"]="30001"
        q["current_vintages"]["reported_carryin"]="30001"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_no_future_or_duplicate_vintage(self):
        for rows in ([vintage(2025,10)],[vintage(2021,10),vintage(2021,20)]):
            with self.subTest(rows=rows),self.assertRaises(WorkpaperError):run(fixture(100000,rows,0))
    def test_old_loss_exceeds_base_requires_review(self):
        with self.assertRaises(WorkpaperError):run(fixture(10000,[vintage(2017,20000)],10000))
    def test_modified_income_mismatch(self):
        q=fixture(100000,[vintage(2021,30000)],30000)
        q["current_vintages"]["modified_income_before_nol"]="100001"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_independent_controls_fail_closed(self):
        for k in fixture()["controls"]:
            q=fixture();q["controls"][k]["amount"]="1"
            with self.subTest(k=k):
                r=run(q);self.assertFalse(r["component_reconciled"])
                self.assertIsNone(r["outputs"]);self.assertIsNone(r["line_candidates"])
    def test_agi_and_nol_base_mismatch(self):
        q=fixture();q["current_vintages"]["taxable_before_nol"]="-195751"
        r=run(refresh(q));self.assertFalse(r["component_reconciled"])
        self.assertIn("172.BASE_MISMATCH",{d["code"] for d in r["diagnostics"]})
    def test_business_capital_source_mismatch(self):
        q=fixture();q["formation"]["business_capital_gains"]["amount"]="59000"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_total_capital_source_mismatch(self):
        q=fixture();q["formation"]["nonbusiness_capital_losses"]["amount"]="19000"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_source_digest_stale(self):
        for k in ("form461","capital","prior_vintages","current_vintages","formation"):
            q=fixture();q[k+"_digest"]="0"*64
            with self.subTest(k=k),self.assertRaises(DiagnosticError):run(q)
    def test_wrong_identity(self):
        q=fixture();q["form461"]["revision_id"]="other"
        with self.assertRaises(DiagnosticError):run(refresh(q))
        q=fixture();q["capital"]["client_id"]="other"
        with self.assertRaises(WorkpaperError):run(refresh(q))
        q=fixture();q["current_vintages"]["source_revision_id"]="other"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_unreconciled_461(self):
        q=fixture();q["form461"]["line_controls"]["2"]["amount"]="-600001"
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_scope_and_formation_review(self):
        for k in SCOPE:
            q=fixture();q["scope"][k]=False
            with self.subTest(k=k),self.assertRaises(WorkpaperError):run(q)
        q=fixture();q["formation"]["agi"]["reviewed"]=False
        with self.assertRaises(WorkpaperError):run(refresh(q))
    def test_no_mutation_and_filing_gates(self):
        q=fixture();before=copy.deepcopy(q);r=run(q)
        self.assertEqual(q,before);self.assertEqual(r,run(q))
        self.assertFalse(any(r[k] for k in ("can_finalize","can_file","can_efile")))

