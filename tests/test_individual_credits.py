import unittest,copy
from taxora.individual_credits import calculate,bind_settlement,review_record,WorkpaperError,digest
from taxora.individual_payroll import usd,cents
def dep(name="child",age=10,claim="ctc",tin="valid_ssn",child=True,domestic=True):
    return dict(dependent_id=name,source_document_id="dep:"+name,claim=claim,age_at_year_end=age,domestic_eligible=domestic,qualifying_child_reviewed=child,tin_status=tin,reviewed=True)
def fixture(deps=(),status="single",agi="50000",tax="10000",priority="0",earned="50000",wh="0",half="0",eitc="0",excess="0",ctc="0",actc="0",tin="valid_ssn",spouse="valid_ssn",credit_limit_lines=None):
    filers=[dict(owner_id="p1",role="taxpayer",tin_status=tin,reviewed=True)]
    if status=="mfj":filers.append(dict(owner_id="p2",role="spouse",tin_status=spouse,reviewed=True))
    lines={key:"0.00" for key in ("1","2","3","4","5b","6d","6f","6l","6m")}
    if credit_limit_lines is None:
        lines["1"]=priority
    else:
        lines.update(credit_limit_lines)
    return dict(schema="taxora/reviewed-child-credits/2",tax_year=2025,client_id="demo",revision_id="r1",source_document_id="credits:review",
        filing_status=status,scope_reviewed=True,ordinary_earned_income_reviewed=True,no_worksheet_b_or_disallowance_reviewed=True,
        agi=agi,magi=agi,filers=filers,dependents=list(deps),line18_tax=tax,
        schedule3_line8=priority,credit_limit_schedule3=lines,earned_income=earned,
        social_medicare_withheld=wh,half_se_tax=half,eitc=eitc,excess_ss_credit=excess,
        controls=dict(source_document_id="credits:control",ctc_count=sum(x["claim"]=="ctc" for x in deps),odc_count=sum(x["claim"]=="odc" for x in deps),reviewed=True,**{"19":ctc,"28":actc}))
def calc(q):return calculate(q,digest(q))
class Credits(unittest.TestCase):
    def test_result_carries_pinned_form_and_instructions_hashes(self):
        r=calc(fixture())
        self.assertEqual(r["source_hashes"],{
            "form":"6936462d67e2309d14a795aa0b88ef613cc6d79617431cfda3a2edf44aea52db",
            "instructions":"bb9788cdf068f9d3a666b2fc351b6bd963e1e848f295d0d01df63848628e1794"})
    def test_empty(self):self.assertEqual(calc(fixture())["return_line_candidates"],{"1040.19":"0.00","1040.28":"0.00"})
    def test_full_ctc(self):self.assertEqual(calc(fixture([dep()],ctc="2200"))["line_candidates"]["14"],"2200.00")
    def test_two_children(self):self.assertEqual(calc(fixture([dep("a"),dep("b")],ctc="4400"))["line_candidates"]["5"],"4400.00")
    def test_odc(self):self.assertEqual(calc(fixture([dep(age=17,claim="odc")],ctc="500"))["line_candidates"]["7"],"500.00")
    def test_odc_only_no_refund(self):self.assertEqual(calc(fixture([dep(age=17,claim="odc")],tax="0"))["line_candidates"]["27"],"0.00")
    def test_no_child_ssn_odc(self):self.assertEqual(calc(fixture([dep(claim="odc",tin="itin")],ctc="500"))["line_candidates"]["6"],1)
    def test_filer_itin_odc(self):self.assertEqual(calc(fixture([dep(claim="odc")],tin="itin",ctc="500"))["line_candidates"]["14"],"500.00")
    def test_joint_one_ssn(self):self.assertEqual(calc(fixture([dep()],status="mfj",spouse="itin",ctc="2200"))["line_candidates"]["14"],"2200.00")
    def test_phaseout_fraction(self):
        for agi,credit,base in (("200000","2200","0.00"),("200000.01","2150","1000.00"),("201000","2150","1000.00"),("201000.01","2100","2000.00"),("244000","0","44000.00")):
            self.assertEqual(calc(fixture([dep()],agi=agi,ctc=credit))["line_candidates"]["10"],base)
    def test_joint_phaseout(self):self.assertEqual(calc(fixture([dep()],status="mfj",agi="401001",ctc="2100"))["line_candidates"]["11"],"100.00")
    def test_refundable_cap(self):self.assertEqual(calc(fixture([dep()],tax="0",actc="1700"))["line_candidates"]["27"],"1700.00")
    def test_credit_limit(self):
        r=calc(fixture([dep()],tax="1500",priority="500",ctc="1000",actc="1200"))
        self.assertEqual(r["credit_limit_worksheet_a"]["5"],"1000.00");self.assertEqual(r["line_candidates"]["27"],"1200.00")
    def test_credit_limit_worksheet_a_sums_only_its_specified_schedule3_lines(self):
        r=calc(fixture(tax="10000",priority="7000",credit_limit_lines={"1":"1000","3":"2000","6l":"1500"}))
        self.assertEqual(r["credit_limit_worksheet_a"]["2"],"4500.00")
        self.assertEqual(r["line_candidates"]["13"],"5500.00")
        self.assertEqual(r["return_line_candidates"]["1040.19"],"0.00")
    def test_schedule3_line8_is_independent_from_worksheet_a_priority_sum(self):
        r=calc(fixture(tax="10000",priority="7000",credit_limit_lines={"1":"1000"}))
        self.assertEqual(r["line_candidates"]["13"],"9000.00")
    def test_credit_limit_schedule3_requires_exact_lines(self):
        q=fixture();q["credit_limit_schedule3"].pop("6m")
        with self.assertRaises(WorkpaperError):calc(q)
    def test_credit_limit_schedule3_rejects_negative_amounts(self):
        q=fixture(credit_limit_lines={"1":"-0.01"})
        with self.assertRaises(WorkpaperError):calc(q)
    def test_schedule3_line8_overage_reports_form1040_line20(self):
        from taxora.diagnostics import DiagnosticError
        q=fixture(tax="1",priority="2",credit_limit_lines={})
        with self.assertRaises(DiagnosticError) as cm:calc(q)
        self.assertEqual(cm.exception.diagnostic.line,"20")
    def test_schedule3_line8_rejects_negative_total(self):
        q=fixture(priority="-0.01")
        with self.assertRaises(WorkpaperError):calc(q)
    def test_earned_floor(self):
        for earned in ("0","2500"):
            self.assertEqual(calc(fixture([dep()],tax="0",earned=earned))["line_candidates"]["20"],"0.00")
    def test_partial_earned(self):
        self.assertEqual(calc(fixture([dep()],tax="0",earned="12500",actc="1500"))["line_candidates"]["27"],"1500.00")
    def test_three_alternative(self):
        r=calc(fixture([dep("a"),dep("b"),dep("c")],tax="0",earned="10000",wh="2500",half="500",eitc="200",excess="100",actc="2700"))
        self.assertTrue(r["part_ii_b_used"]);self.assertEqual(r["line_candidates"]["25"],"2700.00")
    def test_three_alt_skipped(self):
        r=calc(fixture([dep("a"),dep("b"),dep("c")],tax="0",earned="50000",actc="5100"))
        self.assertFalse(r["part_ii_b_used"]);self.assertEqual(r["line_candidates"]["27"],"5100.00")
    def test_three_alt_floor(self):
        r=calc(fixture([dep("a"),dep("b"),dep("c")],tax="0",earned="5000",wh="10",eitc="100",actc="375"))
        self.assertEqual(r["line_candidates"]["25"],"0.00")
    def test_no_part_b_for_two(self):
        r=calc(fixture([dep("a"),dep("b")],tax="0",earned="5000",wh="10000",actc="375"))
        self.assertFalse(r["part_ii_b_used"])
    def test_no_mutation(self):
        q=fixture([dep()],ctc="2200");before=copy.deepcopy(q);r=calc(q)
        self.assertEqual(q,before);self.assertFalse(r["can_file"])
    def test_review_record(self):
        q=fixture([dep()],ctc="2200")
        r=review_record({"questionnaire":q,"source_digest":digest(q)})
        self.assertEqual(r["return_line_candidates"]["1040.19"],"2200.00")
    def test_review_record_rejects_extra_fields(self):
        q=fixture()
        with self.assertRaises(WorkpaperError):
            review_record({"questionnaire":q,"source_digest":digest(q),"unexpected":True})
class Guards(unittest.TestCase):
    def reject(self,q):
        with self.assertRaises(WorkpaperError):calc(q)
    def test_wrong_year(self):q=fixture();q["tax_year"]=2026;self.reject(q)
    def test_no_ssn(self):self.reject(fixture([dep()],tin="itin"))
    def test_missing_child_ssn(self):self.reject(fixture([dep(tin="itin")]))
    def test_age17(self):self.reject(fixture([dep(age=17)]))
    def test_invalid_odc_double(self):self.reject(fixture([dep(claim="odc")]))
    def test_foreign_dependent(self):self.reject(fixture([dep(domestic=False)]))
    def test_late_tin(self):self.reject(fixture([dep(age=18,claim="odc",tin="none_or_late")]))
    def test_duplicate_dependent(self):self.reject(fixture([dep(),dep()]))
    def test_self_dependent(self):self.reject(fixture([dep("p1")]))
    def test_filer_roster(self):q=fixture(status="mfj");q["filers"].pop();self.reject(q)
    def test_priority_excess(self):self.reject(fixture(tax="1",priority="2"))
    def test_unreviewed(self):q=fixture();q["scope_reviewed"]=False;self.reject(q)
    def test_special_credit_scope(self):q=fixture();q["no_worksheet_b_or_disallowance_reviewed"]=False;self.reject(q)
    def test_control_mismatch(self):self.reject(fixture([dep()]))
    def test_agi_mismatch(self):q=fixture();q["magi"]="1000";self.reject(q)
    def test_agi_mismatch_carries_actionable_diagnostic(self):
        from taxora.diagnostics import DiagnosticError
        q=fixture();q["magi"]="1000"
        with self.assertRaises(DiagnosticError) as cm: calc(q)
        self.assertEqual(cm.exception.diagnostic.form, "Form 8812")
        self.assertIn("AGI", cm.exception.diagnostic.message)
        self.assertTrue(cm.exception.diagnostic.fix)
    def test_priority_credit_overage_carries_actionable_diagnostic(self):
        from taxora.diagnostics import DiagnosticError
        q=fixture(tax="1", priority="0",credit_limit_lines={"1":"2"})
        with self.assertRaises(DiagnosticError) as cm: calc(q)
        self.assertEqual(cm.exception.diagnostic.line, "13")
        self.assertTrue(cm.exception.diagnostic.fix)
    def test_stale_digest(self):
        q=fixture();h=digest(q);q["earned_income"]="1"
        with self.assertRaises(WorkpaperError):calculate(q,h)
class Bound(unittest.TestCase):
    def test_retirement_zero_credits(self):
        from test_regular_tax_cli import refund_example
        env=refund_example();q=fixture(agi="43780",tax="2105",earned="0")
        r=bind_settlement(q,digest(q),env,digest(env))
        self.assertEqual(r["1040_line_candidates"]["35a"],"395.00")
    def test_unbound_credits_rejected(self):
        from test_regular_tax_cli import refund_example
        env=refund_example();q=fixture([dep()],agi="43780",tax="2105",earned="0",ctc="2105")
        with self.assertRaises(WorkpaperError):bind_settlement(q,digest(q),env,digest(env))
    def test_earned_income_mismatch(self):
        from test_regular_tax_cli import refund_example
        env=refund_example();q=fixture(agi="43780",tax="2105",earned="1000")
        with self.assertRaises(WorkpaperError):bind_settlement(q,digest(q),env,digest(env))
