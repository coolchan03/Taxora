import unittest,json,copy
from taxora.individual_settlement import (calculate, calculate_with_diagnostics, review_record,
    CONTROLS, CATEGORIES, SettlementDiagnosticError, WorkpaperError)
from taxora.individual_payroll import calculate as payroll,digest,cents,usd
from test_individual_payroll import req,w,a

def fixture(p=None,values=None,penalty="0",mode="reviewed_calculation",applied="0"):
    p=p if p is not None else req()
    v=dict.fromkeys(CATEGORIES,0);v.update({"16":1000000,"25a":1200000});v.update(values or {})
    pay=payroll(p,digest(p))["return_line_candidates"]
    l={k:v[k] for k in ("16","17","19","20","25a","25b","27a","28","29","30")}
    l["23"]=v["23_other"]+cents(pay["schedule2.4"])+cents(pay["schedule2.11"])
    l["24"]=max(0,l["16"]+l["17"]-l["19"]-l["20"])+l["23"]
    l["25c"]=v["25c_other"]+cents(pay["1040.25c.additional_medicare_component"])
    l["25d"]=l["25a"]+l["25b"]+l["25c"]
    l["26"]=v["26_estimated"]+v["26_prior_overpayment"]
    l["31"]=v["31_other"]+cents(pay["schedule3.11"])
    l["32"]=sum(l[k] for k in ("27a","28","29","30","31"))
    l["33"]=l["25d"]+l["26"]+l["32"]
    ids={k:p[k] for k in ("client_id","revision_id")}
    c={"schema":"taxora/reviewed-1040-settlement/1","tax_year":2025,**ids,"source_document_id":"return:review",
       "filing_status":p["filing_status"],"scope_reviewed":True,"line_controls":{k:usd(l[k]) for k in CONTROLS},
       "penalty":{"mode":mode,"amount":penalty,"source_document_id":"penalty:review","reviewed":True},
       "refund_allocation":{"apply_to_next_year":applied,"reviewed":True}}
    inv={"schema":"taxora/reviewed-1040-settlement-inventory/1","tax_year":2025,**ids,"source_document_id":"ledger:review",
        "scope_reviewed":True,"items":[{"item_id":"item:"+k,"source_document_id":"doc:"+k,
          "category":k,"amount":usd(n),"reviewed":True} for k,n in v.items() if n]}
    return c,inv,p
def pins(d):return dict(zip(("current","inventory","payroll"),map(digest,d)))
def run(d):return calculate(*d,pins(d))
def lines(d):return run(d)["line_candidates"]

class SettlementArithmetic(unittest.TestCase):
    def test_review_record(self):
        current, inventory, payroll = fixture()
        trusted=pins((current, inventory, payroll))
        result=review_record({"current":current,"inventory":inventory,"payroll":payroll,"trusted":trusted})
        self.assertEqual(result["schema"],"taxora/1040-settlement-workpaper/1")
    def test_review_record_rejects_extra_fields(self):
        current, inventory, payroll = fixture()
        trusted=pins((current, inventory, payroll))
        with self.assertRaises(WorkpaperError):
            review_record({"current":current,"inventory":inventory,"payroll":payroll,"trusted":trusted,"extra":True})
    def test_refund(self):
        l=lines(fixture());self.assertEqual((l["24"],l["33"],l["34"],l["35a"],l["37"]),("10000.00","12000.00","2000.00","2000.00","0.00"))
    def test_apply_and_penalty(self):
        l=lines(fixture(penalty="250",applied="500"));self.assertEqual((l["34"],l["35a"],l["36"],l["37"],l["38"]),("2000.00","1250.00","500.00","0.00","250.00"))
    def test_penalty_exceeds_overpayment(self):
        l=lines(fixture(penalty="2500"));self.assertEqual((l["34"],l["35a"],l["36"],l["37"]),("2000.00","0.00","0.00","500.00"))
    def test_penalty_equals_overpayment(self):
        l=lines(fixture(penalty="2000"));self.assertEqual((l["35a"],l["37"]),("0.00","0.00"))
    def test_balance_plus_penalty(self):
        l=lines(fixture(values={"25a":800000},penalty="100"));self.assertEqual(l["37"],"2100.00")
    def test_break_even_penalty(self):self.assertEqual(lines(fixture(values={"25a":1000000},penalty="100"))["37"],"100.00")
    def test_irs_calculates(self):
        r=run(fixture(penalty=None,mode="irs_calculates"))
        self.assertIsNone(r["line_candidates"]["38"]);self.assertTrue(r["irs_penalty_unresolved"])
        self.assertEqual(r["line_candidates"]["35a"],"2000.00")
    def test_no_penalty(self):self.assertIsNone(lines(fixture(mode="reviewed_no_penalty"))["38"])
    def test_credit_floor(self):
        l=lines(fixture(values={"16":1000,"19":2000,"23_other":500,"25a":0}))
        self.assertEqual((l["22"],l["24"],l["37"]),("0.00","5.00","5.00"))
    def test_refundable_credits(self):
        l=lines(fixture(values={"27a":100000,"28":50000,"29":10000,"30":250000,"31_other":20000}))
        self.assertEqual(l["32"],"4300.00");self.assertEqual(l["35a"],"6300.00")
    def test_withholding_categories(self):
        l=lines(fixture(values={"25a":200000,"25b":100000,"25c_other":20000,"26_estimated":500000,"26_prior_overpayment":30000}))
        self.assertEqual(l["25d"],"3200.00");self.assertEqual(l["26"],"5300.00");self.assertEqual(l["37"],"1500.00")
    def test_payroll_self_employment(self):
        p=req(aa=[a("schedule:c","p1","100000")]);l=lines(fixture(p))
        self.assertEqual(l["23"],"14129.55");self.assertEqual(l["24"],"24129.55")
    def test_multiple_employer_credit(self):
        p=req(ws=[w("w1","p1","e1","120000","120000"),w("w2","p1","e2","120000","120000")]);l=lines(fixture(p))
        self.assertEqual(l["31"],"3961.80");self.assertEqual(l["23"],"360.00");self.assertEqual(l["35a"],"5601.80")
    def test_combined_addmed_withholding(self):
        p=req(ws=[w("w1","p1","e1","176100","220000",box4="10918.20",box6="3370.00")])
        l=lines(fixture(p,values={"25c_other":10000}))
        self.assertEqual(l["23"],"180.00");self.assertEqual(l["25c"],"280.00")
    def test_conservation_grid(self):
        for tax in (0,100,1500,10000):
            for pay in (0,100,1500,12000):
                for p in (0,25,1000,14000):
                    l=lines(fixture(values={"16":tax*100,"25a":pay*100},penalty=str(p)))
                    self.assertEqual(cents(l["35a"])-cents(l["37"]),(pay-tax-p)*100)

class Validation(unittest.TestCase):
    def reject(self,d):
        with self.assertRaises(WorkpaperError):run(d)
    def test_year(self):d=fixture();d[0]["tax_year"]=2024;self.reject(d)
    def test_client(self):d=fixture();d[1]["client_id"]="other";self.reject(d)
    def test_revision(self):d=fixture();d[1]["revision_id"]="other";self.reject(d)
    def test_payroll_status(self):d=fixture();d[0]["filing_status"]="hoh";self.reject(d)
    def test_unreviewed(self):d=fixture();d[0]["scope_reviewed"]=False;self.reject(d)
    def test_payment_controls(self):d=fixture();d[0]["line_controls"]["33"]="0";self.reject(d)
    def test_total_tax_controls(self):d=fixture();d[0]["line_controls"]["24"]="0";self.reject(d)
    def test_duplicate_item(self):d=fixture();d[1]["items"].append(d[1]["items"][0]);self.reject(d)
    def test_duplicate_evidence(self):
        d=fixture();x=copy.deepcopy(d[1]["items"][0]);x["item_id"]="different";d[1]["items"].append(x);self.reject(d)
    def test_payroll_reserved_category(self):d=fixture();d[1]["items"][0]["category"]="23_se";self.reject(d)
    def test_unknown_penalty(self):d=fixture();d[0]["penalty"]["mode"]="unknown";self.reject(d)
    def test_irs_amount_mismatch(self):self.reject(fixture(mode="irs_calculates",penalty="1"))
    def test_none_amount_mismatch(self):self.reject(fixture(mode="reviewed_no_penalty",penalty="1"))
    def test_overapply(self):self.reject(fixture(penalty="500",applied="1500.01"))
    def test_unknown_penalty_election(self):self.reject(fixture(mode="irs_calculates",penalty=None,applied="1"))
    def test_payroll_correction(self):
        p=req(ws=[w("w1","p1","e1","176100","176100",box4="12000.00")]);self.reject(fixture(p))
    def test_stale_digest(self):
        d=fixture();h=pins(d);d[0]["refund_allocation"]["apply_to_next_year"]="1"
        with self.assertRaises(WorkpaperError):calculate(*d,h)
    def test_no_posting(self):
        d=fixture();before=copy.deepcopy(d);r=run(d);self.assertEqual(d,before)
        for k in ("can_finalize","can_file","can_efile"):self.assertFalse(r[k])
        self.assertEqual(json.loads(json.dumps(r)),r)

    def test_structured_wrapper_preserves_success(self):
        self.assertEqual(calculate_with_diagnostics(*fixture(), pins(fixture()))["tax_year"], 2025)

    def test_structured_wrapper_locates_legacy_refusal(self):
        d = fixture(); d[0]["tax_year"] = 2024
        with self.assertRaises(SettlementDiagnosticError) as cm:
            calculate_with_diagnostics(*d, pins(d))
        self.assertEqual(cm.exception.diagnostic.form, "Form 1040")
        self.assertEqual(cm.exception.diagnostic.line, "settlement")
        self.assertIn("Correct the reviewed settlement source", cm.exception.diagnostic.fix)
