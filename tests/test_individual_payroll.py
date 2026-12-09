import unittest,json
from taxora.individual_payroll import *

def w(doc,p,e,ss,med,box4=None,box6=None,tips="0"):
    s=cents(ss)+cents(tips); m=cents(med)
    return dict(document_id=doc,owner_id=p,employer_id=e,box3=ss,box7=tips,
        box4=usd(rate(s,62,1000)) if box4 is None else box4,box5=med,
        box6=usd(rate(m,145,10000)+rate(max(0,m-20000000),9,1000)) if box6 is None else box6,reviewed=True)
def a(doc,p,n,kind="schedule_c_31"):
    return dict(document_id=doc,owner_id=p,activity_id="activity:"+doc,source=kind,net_se_income=n,reviewed=True)
def req(status="single",ws=(),aa=()):
    people=[dict(owner_id="p1",role="taxpayer")]
    if status=="mfj":people.append(dict(owner_id="p2",role="spouse"))
    controls=[]
    for person in people:
        p=person["owner_id"]; ww=[x for x in ws if x["owner_id"]==p]; ac=[x for x in aa if x["owner_id"]==p]
        t=[sum(cents(x["box3"])+cents(x["box7"]) for x in ww)]+[sum(cents(x[k]) for x in ww) for k in ("box4","box5","box6")]
        t.extend(sum(cents(x["net_se_income"],True) for x in ac if x["source"] in kinds) for kinds in (FARM,NONFARM))
        controls.append(dict(owner_id=p,source_document_id="control:"+p,reviewed=True,**{k:usd(v) for k,v in zip(TOTALS,t)}))
    return dict(schema="taxora/reviewed-employment-tax/1",tax_year=2025,client_id="demo",revision_id="r1",
        filing_status=status,scope_reviewed=True,people=people,w2s=list(ws),activities=list(aa),controls=controls)
def calc(d):return calculate(d,digest(d))
def se(r,p="p1"):return r["persons"][p]["schedule_se"]["line_candidates"]
def med(r):return r["form8959"]["line_candidates"]
def ret(r,k):return r["return_line_candidates"][k]
class EmploymentTaxTests(unittest.TestCase):
    def test_result_carries_pinned_source_hashes(self):
        result=calc(req())
        self.assertEqual(result["source_hashes"],{
            "SE":"05bc2b3e1dfca65d8c6fc6d652af4fa3736e953c6575d6e9f82590484677d347",
            "SE-instructions":"ea9e3120706f9d5e21ce1c6cbec256b5e2e2bf02c44759773d9236462cf4d800",
            "8959":"13e64004948331d2b708c80b1b664bf69675028edd0b84f2de6e3ca9afaa996d",
            "8959-instructions":"1d223be73b4bac959a00e9b55784297bafa73a986567987c083671abf687b68f",
            "excess-SS":"482e9c487c608f1bbeaceef35bc3c0933e8b35443cfff447e4279d590468364a"})

    def test_review_record(self):
        q=req(aa=[a("c","p1","100000")])
        result=review_record({"request":q,"source_digest":digest(q)})
        self.assertEqual(result["schema"],"taxora/employment-tax-workpaper/1")
    def test_review_record_rejects_extra_fields(self):
        q=req()
        with self.assertRaises(WorkpaperError):
            review_record({"request":q,"source_digest":digest(q),"extra":True})
    def test_ordinary_se(self):
        r=calc(req(aa=[a("c","p1","100000")]))
        self.assertEqual(se(r)["6"],"92350.00")
        self.assertEqual(se(r)["10"],"11451.40")
        self.assertEqual(se(r)["11"],"2678.15")
        self.assertEqual(se(r)["12"],"14129.55")
        self.assertEqual(ret(r,"schedule1.15"),"7064.78")
    def test_zero_loss(self):
        for val in ("0","-10000"):
            r=calc(req(aa=[a("c","p1",val)]))
            self.assertEqual(se(r)["6"],"0.00");self.assertEqual(se(r)["12"],"0.00")
            self.assertFalse(r["persons"]["p1"]["schedule_se"]["required_candidate"])
    def test_399(self):
        r=calc(req(aa=[a("c","p1","433.12")]))
        self.assertEqual(se(r)["4c"],"399.99");self.assertEqual(se(r)["12"],"0.00")
    def test_400(self):
        r=calc(req(aa=[a("c","p1","433.14")]))
        self.assertEqual(se(r)["12"],"61.20")
        self.assertTrue(r["persons"]["p1"]["schedule_se"]["required_candidate"])
    def test_fractional_boundary(self):
        with self.assertRaises(WorkpaperError):calc(req(aa=[a("c","p1","433.13")]))
    def test_net_sources(self):
        r=calc(req(aa=[a("f","p1","-5000","schedule_f_34"),a("c","p1","15000"),a("k","p1","10000","1065_k1_14a_nonfarm")]))
        self.assertEqual(se(r)["1a"],"-5000.00");self.assertEqual(se(r)["2"],"25000.00")
        self.assertEqual(se(r)["6"],"18470.00")
    def test_partial_wage_cap(self):
        r=calc(req(ws=[w("w","p1","e","170000","170000")],aa=[a("c","p1","20000")]))
        self.assertEqual(se(r)["9"],"6100.00");self.assertEqual(se(r)["10"],"756.40")
        self.assertEqual(se(r)["11"],"535.63")
    def test_full_wage_cap(self):
        r=calc(req(ws=[w("w","p1","e","176100","180000")],aa=[a("c","p1","10000")]))
        self.assertEqual(se(r)["10"],"0.00");self.assertEqual(se(r)["11"],"267.82")
    def test_high_se(self):
        r=calc(req(aa=[a("c","p1","300000")]))
        self.assertEqual(se(r)["10"],"21836.40");self.assertEqual(se(r)["11"],"8034.45")
        self.assertEqual(med(r)["18"],"693.45");self.assertEqual(ret(r,"schedule1.15"),"14935.43")
    def test_tips_wage_cap(self):
        r=calc(req(ws=[w("w","p1","e","150000","176100",tips="26100")],aa=[a("c","p1","10000")]))
        self.assertEqual(se(r)["8a"],"176100.00");self.assertEqual(se(r)["10"],"0.00")
    def test_spouse_wage_cap_separate(self):
        r=calc(req("mfj",[w("w","p1","e","176100","190000")],[a("c","p2","10000")]))
        self.assertEqual(se(r,"p2")["10"],"1145.14");self.assertEqual(se(r)["12"],"0.00")
    def test_spouse_loss_separate(self):
        r=calc(req("mfj",aa=[a("c1","p1","100000"),a("c2","p2","-50000")]))
        self.assertEqual(med(r)["8"],"92350.00");self.assertEqual(ret(r,"schedule2.4"),"14129.55")
    def test_aggregate_before_rounding(self):
        r=calc(req(aa=[a("a","p1","100.01"),a("b","p1","900.01")]))
        self.assertEqual(se(r)["6"],"923.52")
    def test_med_wages(self):
        r=calc(req(ws=[w("w","p1","e","176100","230000")]))
        self.assertEqual(med(r)["7"],"270.00");self.assertEqual(med(r)["24"],"270.00")
    def test_irs_joint_example(self):
        r=calc(req("mfj",[w("w","p1","e","130000","130000")],[a("c","p2","151597.18")]))
        self.assertEqual(med(r)["8"],"140000.00");self.assertEqual(med(r)["11"],"120000.00")
        self.assertEqual(med(r)["13"],"180.00")
    def test_mfs(self):
        r=calc(req("mfs",[w("w","p1","e","150000","150000")]))
        self.assertEqual(med(r)["7"],"225.00");self.assertEqual(med(r)["24"],"0.00")
    def test_joint_withholding_only(self):
        r=calc(req("mfj",[w("w","p1","e","176100","220000")]))
        self.assertEqual(med(r)["18"],"0.00");self.assertEqual(med(r)["24"],"180.00")
        self.assertTrue(r["form8959"]["required_candidate"])
    def test_multi_employer_no_additional_withholding(self):
        r=calc(req(ws=[w("w1","p1","e1","120000","120000"),w("w2","p1","e2","120000","120000")]))
        self.assertEqual(med(r)["7"],"360.00");self.assertEqual(med(r)["24"],"0.00")
        self.assertEqual(ret(r,"schedule3.11"),"3961.80")
    def test_both_med_parts(self):
        r=calc(req(ws=[w("w","p1","e","176100","220000")],aa=[a("c","p1","100000")]))
        self.assertEqual(med(r)["7"],"180.00");self.assertEqual(med(r)["13"],"831.15")
        self.assertEqual(med(r)["18"],"1011.15")
    def test_single_hoh_qss_equal_threshold(self):
        for status in ("single","hoh","qss"):
            r=calc(req(status,[w("w","p1","e","176100","200000")]))
            self.assertEqual(med(r)["18"],"0.00")
    def test_skip_parts(self):
        r=calc(req());self.assertFalse(r["form8959"]["required_candidate"])
        self.assertIn("14",r["form8959"]["skip_lines"])
    def test_spouses_no_shared_ss_credit(self):
        r=calc(req("mfj",[w("a","p1","e1","120000","120000"),w("b","p2","e2","120000","120000")]))
        self.assertEqual(ret(r,"schedule3.11"),"0.00")
    def test_employer_excess(self):
        r=calc(req(ws=[w("a","p1","e","176100","180000",box4="12000")]))
        self.assertEqual(ret(r,"schedule3.11"),"0.00")
        self.assertEqual(r["employer_correction_not_return_credit"],"1081.80")
    def test_cap_per_employer(self):
        r=calc(req(ws=[w("a","p1","e1","176100","180000",box4="12000"),w("b","p1","e2","10000","10000")]))
        self.assertEqual(ret(r,"schedule3.11"),"620.00")
        self.assertEqual(r["employer_correction_not_return_credit"],"1081.80")
    def test_same_employer_split(self):
        r=calc(req(ws=[w("a","p1","e","120000","120000"),w("b","p1","e","120000","120000")]))
        self.assertEqual(ret(r,"schedule3.11"),"0.00")
        self.assertEqual(r["employer_correction_not_return_credit"],"3961.80")
    def test_exact_wage_cap(self):
        r=calc(req(ws=[w("a","p1","e1","100000","100000"),w("b","p1","e2","76100","76100")]))
        self.assertEqual(ret(r,"schedule3.11"),"0.00")
    def test_both_spouses_ss_credit(self):
        r=calc(req("mfj",[w("a","p1","e1","176100","180000"),w("b","p1","e2","10000","10000"),
                         w("c","p2","e3","176100","180000"),w("d","p2","e4","20000","20000")]))
        self.assertEqual(ret(r,"schedule3.11"),"1860.00")

class Guards(unittest.TestCase):
    def test_workpaper_error_carries_structured_diagnostic(self):
        error = WorkpaperError("Bad reviewed amount", line="W-2", fix="Correct the reviewed amount.")
        self.assertEqual(error.diagnostic.form, "Reviewed workpaper")
        self.assertEqual(error.diagnostic.line, "W-2")
        self.assertEqual(error.diagnostic.fix, "Correct the reviewed amount.")

    def test_structured_entry_point_exposes_typed_refusal(self):
        from taxora.diagnostics import DiagnosticError
        d = req(); d["tax_year"] = 2024
        with self.assertRaises(PayrollDiagnosticError) as cm:
            calculate_with_diagnostics(d, digest(d))
        self.assertIsInstance(cm.exception, DiagnosticError)
        self.assertEqual(cm.exception.diagnostic.line, "input")
    def reject(self,d):
        with self.assertRaises(WorkpaperError):calc(d)
    def test_wrong_year(self):
        for y in (2024,2026,True,"2025"):
            d=req();d["tax_year"]=y;self.reject(d)
    def test_stale_digest(self):
        d=req();h=digest(d);d["revision_id"]="r2"
        with self.assertRaises(WorkpaperError):calculate(d,h)
    def test_missing_review(self):
        d=req();d["scope_reviewed"]=False;self.reject(d)
    def test_missing_controls(self):
        d=req();d["controls"]=[];self.reject(d)
    def test_control_mismatch(self):
        d=req();d["controls"][0]["medicare_wages"]="1";self.reject(d)
    def test_duplicate_source(self):
        x=w("a","p1","e","100","100");self.reject(req(ws=[x,x]))
    def test_cross_person(self):
        d=req();d["w2s"]=[w("a","p2","e","100","100")];self.reject(d)
    def test_duplicate_activity(self):
        x=a("a","p1","1000");y=a("b","p1","1000");y["activity_id"]=x["activity_id"]
        self.reject(req(aa=[x,y]))
    def test_unsupported_source(self):
        self.reject(req(aa=[a("a","p1","1000","1120S_distribution")]))
    def test_invalid_wages(self):
        self.reject(req(ws=[w("a","p1","e","50000","49999")]))
    def test_unreviewed_w2(self):
        d=req(ws=[w("a","p1","e","100","100")]);d["w2s"][0]["reviewed"]=1;self.reject(d)
    def test_unreviewed_activity(self):
        d=req(aa=[a("a","p1","100")]);d["activities"][0]["reviewed"]=False;self.reject(d)
    def test_wrong_roster(self):
        d=req();d["filing_status"]="mfj";self.reject(d)
    def test_duplicate_person(self):
        d=req("mfj");d["people"][1]["owner_id"]="p1";self.reject(d)
    def test_invalid_amount(self):
        for v in (False,0,0.0,None,"NaN","1.001","1e3","001","-1","9999999999999"):
            d=req();d["controls"][0]["ss_wages_tips"]=v;self.reject(d)
    def test_extra_key(self):
        d=req();d["unexpected"]=0;self.reject(d)
    def test_control_reuse(self):
        d=req(ws=[w("a","p1","e","0","0")]);d["controls"][0]["source_document_id"]="a";self.reject(d)
    def test_not_filable(self):
        d=req();r=calc(d);self.assertFalse(r["can_finalize"]);self.assertFalse(r["can_file"]);self.assertFalse(r["can_efile"])
        self.assertEqual(json.loads(json.dumps(r)),r);self.assertEqual(r["input_digest"],digest(d))
    def test_unreviewed_control(self):
        d=req();d["controls"][0]["reviewed"]=False;self.reject(d)
    def test_stable_output_sources(self):
        d=req(ws=[w("b","p1","e","10","10"),w("a","p1","e","10","10")]);r=calc(d)
        self.assertEqual(r["persons"]["p1"]["source_document_ids"],["a","b","control:p1"])
if __name__=="__main__":unittest.main()
