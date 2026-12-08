import copy, unittest
from taxora.individual_deductions import calculate, digest, WorkpaperError
from taxora.diagnostics import DiagnosticError

def person(owner="p1",role="taxpayer",birth="1980-01-01",blind=False,dependent=False,ssn=True):
    return dict(owner_id=owner,role=role,birth_date=birth,blind_qualified=blind,
                can_be_claimed=dependent,valid_ssn=ssn,reviewed=True)
def req(status="single",agi="50000",people=None):
    return dict(schema="taxora/reviewed-1040-deductions/1",tax_year=2025,client_id="c1",
        revision_id="r1",source_document_id="review1",filing_status=status,scope_reviewed=True,
        agi=agi,magi=agi,people=people if people is not None else
        ([person(),person("p2","spouse")] if status=="mfj" else [person()]),
        standard=dict(method="standard",itemized_allowed="0",dependent_earned_income="0",
        mfs_spouse_itemizes=False,mfs_spouse_additional_boxes=0,mfs_spouse_eligible_reviewed=False,reviewed=True),
        employee_tips=[],business_tips=[],overtime=[],vehicles=[])
def result(r): return calculate(r,digest(r))
def line(r,n): return result(r)["schedule1a"]["line_candidates"][n]
def standard(r):return result(r)["standard"]["standard_allowed"]
def emp(a="10000",b="0",owner="p1",source="w2"):return dict(owner_id=owner,source_document_id=source,qualified_box7=a,qualified_4137_row_a=b,reviewed=True)
def bus(a="10000",profit="10000"):return dict(owner_id="p1",source_document_id="nec",qualified_tips=a,net_trade_profit=profit,reviewed=True)
def ot(a="10000",owner="p1",source="w2",kind="w2"):return dict(owner_id=owner,source_document_id=source,qualified_premium=a,kind=kind,reviewed=True)
def car(a="5000",b="0",vehicle="car1",source="l1"):return dict(owner_id="p1",source_document_id=source,vehicle_id=vehicle,qualified_interest=a,deducted_elsewhere=b,reviewed=True)

class StandardTests(unittest.TestCase):
    def test_cli_action_prints_standard_deduction(self):
        import contextlib, io, json
        from unittest.mock import patch
        from taxora.__main__ import main
        request = req()
        payload = {"request": request, "pin": digest(request)}
        output = io.StringIO()
        with patch("pathlib.Path.open", return_value=contextlib.nullcontext(io.StringIO(json.dumps(payload)))), \
                contextlib.redirect_stdout(output):
            code = main(["--individual-deductions", "synthetic-deductions.json"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["return_line_candidates"]["1040.12e"], "15750.00")
    def test_filing_status_bases(self):
        for status,expected in (("single","15750.00"),("mfs","15750.00"),("mfj","31500.00"),("qss","31500.00"),("hoh","23625.00")):
            with self.subTest(status=status):self.assertEqual(standard(req(status)),expected)
    def test_cutoff(self):
        self.assertEqual(standard(req(people=[person(birth="1961-01-01")])),"17750.00")
        self.assertEqual(standard(req(people=[person(birth="1961-01-02")])),"15750.00")
    def test_joint_four_boxes(self):
        self.assertEqual(standard(req("mfj",people=[person(birth="1955-01-01",blind=True),person("p2","spouse","1955-01-01",True)])),"37900.00")
    def test_surviving_spouse_boxes(self):self.assertEqual(standard(req("qss",people=[person(birth="1950-01-01",blind=True)])),"34700.00")
    def test_hoh_blind(self):self.assertEqual(standard(req("hoh",people=[person(blind=True)])),"25625.00")
    def test_dependent_floor_cap_and_boundary(self):
        for earned,expected in (("-400","1350.00"),("0","1350.00"),("900","1350.00"),("900.01","1350.01"),("3000","3450.00"),("20000","15750.00")):
            r=req(people=[person(dependent=True)]);r["standard"]["dependent_earned_income"]=earned
            self.assertEqual(standard(r),expected)
    def test_dependent_age_and_blind(self):
        r=req(people=[person(birth="1955-01-01",blind=True,dependent=True)])
        self.assertEqual(standard(r),"5350.00")
    def test_dependent_joint(self):
        r=req("mfj",people=[person(),person("p2","spouse",dependent=True)])
        r["standard"]["dependent_earned_income"]="20000"; self.assertEqual(standard(r),"20450.00")
    def test_spouse_itemizes_overrides_age(self):
        r=req("mfs",people=[person(birth="1955-01-01",blind=True)])
        r["standard"]["mfs_spouse_itemizes"]=True;self.assertEqual(standard(r),"0.00")
    def test_mfs_additional_spouse_boxes(self):
        r=req("mfs"); r["standard"].update(mfs_spouse_additional_boxes=2,mfs_spouse_eligible_reviewed=True)
        self.assertEqual(standard(r),"18950.00")
    def test_itemized_election_not_automatic(self):
        r=req();r["standard"].update(method="itemized",itemized_allowed="12000")
        self.assertEqual(result(r)["return_line_candidates"]["1040.12e"],"12000.00")
        r["standard"].update(method="standard",itemized_allowed="25000")
        self.assertEqual(result(r)["return_line_candidates"]["1040.12e"],"15750.00")

class NewDeductionTests(unittest.TestCase):
    def test_tips_max_not_sum(self):
        r=req();r["employee_tips"]=[emp("10000","14000")]
        self.assertEqual(line(r,"13"),"14000.00")
    def test_tips_business_profit_cap(self):
        r=req();r["business_tips"]=[bus("12000","8000")]
        self.assertEqual(line(r,"5"),"8000.00")
    def test_tips_business_loss(self):
        r=req();r["business_tips"]=[bus("12000","-1000")]
        self.assertEqual(line(r,"13"),"0.00")
    def test_tips_total_cap(self):
        r=req();r["employee_tips"]=[emp("23000")];r["business_tips"]=[bus("8000","8000")]
        self.assertEqual(line(r,"13"),"25000.00")
    def test_tips_floor_steps(self):
        for agi,expected in (("150000","10000.00"),("150999.99","10000.00"),("151000","9900.00"),("250000","0.00")):
            r=req(agi=agi);r["employee_tips"]=[emp()];self.assertEqual(line(r,"13"),expected)
    def test_tips_joint_threshold(self):
        r=req("mfj","301000");r["employee_tips"]=[emp()]
        self.assertEqual(line(r,"13"),"9900.00")
    def test_overtime_single_cap(self):
        r=req();r["overtime"]=[ot("20000")];self.assertEqual(line(r,"21"),"12500.00")
    def test_overtime_joint_cap(self):
        r=req("mfj","300999.99");r["overtime"]=[ot("18000"),ot("16000","p2","nec","1099")]
        self.assertEqual(line(r,"21"),"25000.00")
    def test_overtime_floor(self):
        r=req(agi="151999.99");r["overtime"]=[ot()]
        self.assertEqual(line(r,"21"),"9900.00")
    def test_car_subtract_business_deduction(self):
        r=req();r["vehicles"]=[car("5000","1000")]
        self.assertEqual(line(r,"23"),"4000.00")
    def test_car_cap_two_vehicles(self):
        r=req();r["vehicles"]=[car("7000"),car("7000","1000","car2","l2")]
        self.assertEqual(line(r,"30"),"10000.00")
    def test_car_ceiling_steps(self):
        for agi,expected in (("100000","5000.00"),("100000.01","4800.00"),("101000","4800.00"),("101000.01","4600.00"),("125000","0.00")):
            r=req(agi=agi);r["vehicles"]=[car()];self.assertEqual(line(r,"30"),expected)
    def test_car_mfs_eligible(self):
        r=req("mfs","100000");r["vehicles"]=[car()]
        self.assertEqual(line(r,"30"),"5000.00")
    def test_car_joint_threshold(self):
        r=req("mfj","200000.01");r["vehicles"]=[car()]
        self.assertEqual(line(r,"30"),"4800.00")
    def test_senior_cutoff(self):
        self.assertEqual(line(req(people=[person(birth="1961-01-01")]),"37"),"6000.00")
        self.assertEqual(line(req(people=[person(birth="1961-01-02")]),"37"),"0.00")
    def test_senior_single_phaseout(self):
        for agi,expected in (("75000","6000.00"),("85000","5400.00"),("175000","0.00")):
            self.assertEqual(line(req(agi=agi,people=[person(birth="1950-01-01")]),"37"),expected)
    def test_senior_joint_per_person_phaseout(self):
        r=req("mfj","160000",[person(birth="1950-01-01"),person("p2","spouse","1955-01-01")])
        self.assertEqual(line(r,"37"),"10800.00")
    def test_senior_one_valid_ssn(self):
        r=req("mfj","160000",[person(birth="1950-01-01",ssn=False),person("p2","spouse","1955-01-01")])
        self.assertEqual(line(r,"37"),"5400.00")
    def test_senior_mfs_disallowed(self):self.assertEqual(line(req("mfs",people=[person(birth="1950-01-01")]),"37"),"0.00")
    def test_senior_itemized_still_eligible(self):
        r=req(people=[person(birth="1950-01-01")]);r["standard"].update(method="itemized",itemized_allowed="20000")
        self.assertEqual(result(r)["return_line_candidates"],{"1040.12e":"20000.00","1040.13b":"6000.00"})
    def test_all_four_parts(self):
        r=req(agi="90000",people=[person(birth="1950-01-01")])
        r.update(employee_tips=[emp()],overtime=[ot()],vehicles=[car()])
        o=result(r)
        self.assertEqual(o["return_line_candidates"]["1040.13b"],"30100.00")
        self.assertEqual(o["income_before_qbi_unfloored"],"42150.00")
        self.assertFalse(o["can_finalize"]);self.assertFalse(o["can_efile"])

class ValidationTests(unittest.TestCase):
    def test_wrong_year(self):
        r=req();r["tax_year"]=2024
        with self.assertRaises(WorkpaperError):result(r)
    def test_stale_digest(self):
        r=req();h=digest(r);r["agi"]="1"
        with self.assertRaises(WorkpaperError):calculate(r,h)
    def test_foreign_magi_scope(self):
        r=req();r["magi"]="60000"
        with self.assertRaises(WorkpaperError):result(r)
    def test_unreviewed(self):
        r=req();r["scope_reviewed"]=False
        with self.assertRaises(WorkpaperError):result(r)
    def test_invalid_date(self):
        r=req(people=[person(birth="1961-02-31")])
        with self.assertRaises(WorkpaperError):result(r)
    def test_invalid_flag(self):
        r=req();r["people"][0]["blind_qualified"]=1
        with self.assertRaises(WorkpaperError):result(r)
    def test_duplicate_owner(self):
        r=req("mfj",people=[person(),person("p1","spouse")])
        with self.assertRaises(WorkpaperError):result(r)
    def test_spouse_source_on_single(self):
        r=req();r["overtime"]=[ot(owner="p2")]
        with self.assertRaises(WorkpaperError):result(r)
    def test_missing_ssn_for_tips(self):
        r=req(people=[person(ssn=False)]);r["employee_tips"]=[emp()]
        with self.assertRaises(WorkpaperError):result(r)
    def test_mfs_overtime_rejected(self):
        r=req("mfs");r["overtime"]=[ot()]
        with self.assertRaises(WorkpaperError):result(r)
    def test_duplicate_overtime_document(self):
        r=req();r["overtime"]=[ot(),ot()]
        with self.assertRaises(WorkpaperError):result(r)
    def test_multiple_employee_tip_records_scope(self):
        r=req();r["employee_tips"]=[emp(),emp(source="w2b")]
        with self.assertRaises(WorkpaperError):result(r)
    def test_duplicate_vehicle(self):
        r=req();r["vehicles"]=[car(),car(source="l2")]
        with self.assertRaises(WorkpaperError):result(r)
    def test_car_interest_not_negative(self):
        r=req();r["vehicles"]=[car("1000","1001")]
        with self.assertRaises(WorkpaperError):result(r)
    def test_unsupported_3_vehicles(self):
        r=req();r["vehicles"]=[car(),car(vehicle="car2",source="l2"),car(vehicle="car3",source="l3")]
        with self.assertRaises(WorkpaperError):result(r)
    def test_mfs_spouse_review_required(self):
        r=req("mfs");r["standard"]["mfs_spouse_additional_boxes"]=1
        with self.assertRaises(WorkpaperError):result(r)
    def test_no_mfs_facts_other_status(self):
        r=req();r["standard"]["mfs_spouse_itemizes"]=True
        with self.assertRaises(WorkpaperError):result(r)
    def test_unknown_fields(self):
        r=req();r["extra"]=True
        with self.assertRaises(WorkpaperError):result(r)
    def test_no_input_mutation(self):
        r=req();before=copy.deepcopy(r);result(r);self.assertEqual(r,before)
