import unittest,copy,json
from taxora.individual_retirement import calculate as retirement,review_record as retirement_review_record,ira_workpaper,pension_workpaper,CONTROL_NAMES,KINDS,IndividualRetirementError
from taxora.individual_income import calculate as income,calculate_with_deductions,review_record,social_security,INCOME,ADJUST,IndividualIncomeError
from taxora.diagnostics import DiagnosticError
from taxora.diagnostics import DiagnosticError
from taxora.individual_payroll import WorkpaperError,cents,usd,digest,calculate as payroll
from test_individual_payroll import req as payroll_fixture,a as business
from test_individual_deductions import req as deduction_fixture

def dist(kind,gross,wh="0",owner="p1",doc=None):
    return dict(owner_id=owner,document_id=doc or "dist:"+kind+":"+owner,kind=kind,gross=gross,federal_withholding=wh,reviewed=True)
def bal(amount,owner="p1",name="one"):
    return dict(owner_id=owner,account_id="acct:"+owner+":"+name,document_id="balance:"+owner+":"+name,year_end_value=amount,reviewed=True)
def contribution(amount,day="2025-01-01",owner="p1",name="one"):
    return dict(owner_id=owner,document_id="contrib:"+owner+":"+name,paid_date=day,amount=amount,reviewed=True)
def pension(gross="24000",cost="26000",age=65,joint=None,months=12,start="2025-01-01",wh="0",owner="p1"):
    return dict(owner_id=owner,contract_id="contract:"+owner,document_id="pension:"+owner,gross=gross,
        federal_withholding=wh,starting_date=start,age_at_start=age,joint_age_at_start=joint,cost=cost,months_paid=months,reviewed=True)
def popen(cost="26000",monthly="100",recovered="1200",start="2024-01-01",owner="p1"):
    return dict(owner_id=owner,contract_id="contract:"+owner,source_document_id="oldpension:"+owner,
        starting_date=start,cost=cost,monthly_exclusion=monthly,recovered=recovered,reviewed=True)


class ReviewRecordTests(unittest.TestCase):
    def test_review_record_requires_linked_records(self):
        with self.assertRaises(IndividualRetirementError):
            retirement_review_record({"current": {}})

    def test_income_review_record_requires_all_linked_records(self):
        with self.assertRaises(IndividualIncomeError):
            review_record({"current": {}, "retirement_current": {}, "retirement_prior": {}, "payroll_request": {}})

def ret_fixture(status="single",opening=None,ds=(),bs=(),cs=(),ps=(),po=(),age50=True):
    opening=opening or {}
    people=[dict(owner_id="p1",role="taxpayer",age50_or_older=age50)]
    if status=="mfj":people.append(dict(owner_id="p2",role="spouse",age50_or_older=age50))
    ids=dict(client_id="demo",filing_status=status)
    prior=dict(schema="taxora/reviewed-retirement-opening/1",tax_year=2024,**ids,revision_id="r0",reviewed=True,
      ira_basis=[dict(owner_id=p["owner_id"],source_document_id="opening:"+p["owner_id"],basis=opening.get(p["owner_id"],"0"),reviewed=True) for p in people],
      pensions=list(po))
    controls=[]
    for person in people:
        p=person["owner_id"];t=dict.fromkeys(CONTROL_NAMES,0);t["opening_basis"]=cents(opening.get(p,"0"))
        for r in ds:
            if r["owner_id"]==p:
                t[r["kind"]]+=cents(r["gross"]);t["federal_withholding"]+=cents(r["federal_withholding"])
        for r in bs:
            if r["owner_id"]==p:t["year_end_value"]+=cents(r["year_end_value"])
        for r in cs:
            if r["owner_id"]==p:t["nondeductible_paid_"+r["paid_date"][:4]]+=cents(r["amount"])
        for r in ps:
            if r["owner_id"]==p:
                t["pension_simplified_gross"]+=cents(r["gross"]);t["federal_withholding"]+=cents(r["federal_withholding"])
        controls.append(dict(owner_id=p,source_document_id="retcontrol:"+p,totals={k:usd(v) for k,v in t.items()},reviewed=True))
    cur=dict(schema="taxora/reviewed-retirement/1",tax_year=2025,**ids,revision_id="r1",people=people,prior_revision_id="r0",
        distributions=list(ds),balances=list(bs),contributions=list(cs),pensions=list(ps),controls=controls,
        no_circular_ira_deduction_reviewed=True,scope_reviewed=True)
    return cur,prior
def rt(pair):
    c,p=pair;return retirement(c,p,dict(current=digest(c),prior=digest(p)))
def ilines(pair,p="p1"):return rt(pair)["ira_by_person"][p]
def rlines(pair):return rt(pair)["return_line_candidates"]
def ss(b,other,status="single",taxex="0",adj="0",apart=False):
    return social_security(cents(b),cents(other,True),cents(taxex),cents(adj),status,apart)

class IRA(unittest.TestCase):
    def test_pretax_distribution(self):
        r=rt(ret_fixture(ds=[dist("traditional_cash","10000","1000")],bs=[bal("90000")]))
        self.assertEqual(r["return_line_candidates"]["1040.4b"],"10000.00")
        self.assertFalse(r["ira_by_person"]["p1"]["part_i_required_candidate"])
        self.assertTrue(r["presentation"]["4a_blank_if_fully_taxable"])
    def test_ordinary_prorata(self):
        r=ilines(ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000")],bs=[bal("80000")]))
        self.assertEqual(r["line_candidates"]["9"],"100000.00")
        self.assertEqual(r["taxable_cash"],"18000.00");self.assertEqual(r["ending_basis"],"8000.00")
    def test_aggregate_all_accounts(self):
        r=ilines(ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000")],bs=[bal("40000",name="a"),bal("40000",name="b")]))
        self.assertEqual(r["taxable_cash"],"18000.00")
    def test_late_contribution_not_available(self):
        r=ilines(ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000")],bs=[bal("80000")],
                    cs=[contribution("2000","2025-02-01",name="a"),contribution("4000","2026-02-01",name="b")]))
        l=r["line_candidates"]
        self.assertEqual(l["1"],"6000.00");self.assertEqual(l["4"],"4000.00")
        self.assertEqual(l["5"],"12000.00");self.assertEqual(l["12"],"2400.00");self.assertEqual(l["14"],"13600.00")
    def test_contribution_only(self):
        r=ilines(ret_fixture(cs=[contribution("7000")],bs=[bal("7000")]))
        self.assertTrue(r["part_i_required_candidate"]);self.assertEqual(r["line_candidates"]["14"],"7000.00")
        self.assertNotIn("9",r["line_candidates"])
    def test_backdoor_simple_reviewed(self):
        r=ilines(ret_fixture(ds=[dist("traditional_conversion","7000")],cs=[contribution("7000")]))
        self.assertTrue(r["part_i_required_candidate"]);self.assertTrue(r["part_ii_required_candidate"])
        self.assertEqual(r["taxable_conversion"],"0.00");self.assertEqual(r["ending_basis"],"0.00")
    def test_full_conversion_prior_basis(self):
        r=ilines(ret_fixture(opening={"p1":"7000"},ds=[dist("traditional_conversion","10000")]))
        self.assertFalse(r["part_i_required_candidate"]);self.assertEqual(r["line_candidates"],{"16":"10000.00","17":"7000.00","18":"3000.00"})
    def test_conversion_and_cash(self):
        r=ilines(ret_fixture(opening={"p1":"15000"},ds=[dist("traditional_cash","10000"),dist("traditional_conversion","20000")],bs=[bal("70000")]))
        self.assertEqual(r["taxable_cash"],"8500.00");self.assertEqual(r["taxable_conversion"],"17000.00");self.assertEqual(r["ending_basis"],"10500.00")
    def test_joint_separate_basis(self):
        r=rt(ret_fixture("mfj",opening={"p1":"10000"},ds=[dist("traditional_cash","10000",owner="p1"),dist("traditional_cash","10000",owner="p2")],
                         bs=[bal("10000","p1"),bal("10000","p2")]))
        self.assertEqual(r["ira_by_person"]["p1"]["taxable_cash"],"5000.00")
        self.assertEqual(r["ira_by_person"]["p2"]["taxable_cash"],"10000.00")
        self.assertEqual(r["return_line_candidates"]["1040.4b"],"15000.00")
    def test_rollover_excluded_from_prorata(self):
        r=rt(ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000"),dist("traditional_rollover","30000")],bs=[bal("80000")]))
        self.assertEqual(r["ira_by_person"]["p1"]["line_candidates"]["9"],"100000.00")
        self.assertEqual(r["return_line_candidates"]["1040.4a"],"50000.00");self.assertTrue(r["presentation"]["4c_rollover"])
    def test_qualified_roth(self):
        l=rlines(ret_fixture(ds=[dist("roth_qualified","20000")]))
        self.assertEqual(l["1040.4a"],"20000.00");self.assertEqual(l["1040.4b"],"0.00")
    def test_fractional_cent_conservation_grid(self):
        for basis in range(1,16):
            for cash in (1,2,7,11):
                for conv in (1,3,9):
                    r=ira_workpaper(basis,0,0,cash,conv,10)
                    recovered=cents(r["basis_recovered"])
                    self.assertLessEqual(recovered,basis);self.assertLessEqual(recovered,cash+conv)
                    self.assertEqual(cents(r["ending_basis"])+recovered,basis)
                    self.assertEqual(cents(r["taxable_cash"])+cents(r["taxable_conversion"])+recovered,cash+conv)
    def test_zero_distributions_preserve_basis(self):
        self.assertEqual(ilines(ret_fixture(opening={"p1":"10000"}))["ending_basis"],"10000.00")

class Pension(unittest.TestCase):
    def test_new_single(self):
        r=rt(ret_fixture(ps=[pension()]))
        l=r["pensions"]["contract:p1"]["line_candidates"]
        self.assertEqual(l["3"],260);self.assertEqual(l["8"],"1200.00");self.assertEqual(l["9"],"22800.00")
        self.assertEqual(l["11"],"24800.00")
    def test_age_bands(self):
        for age,n in ((55,360),(56,310),(60,310),(61,260),(65,260),(66,210),(70,210),(71,160)):
            self.assertEqual(rt(ret_fixture(ps=[pension(age=age)]))["pensions"]["contract:p1"]["table_periods"],n)
    def test_joint_bands(self):
        for age,other,n in ((55,55,410),(55,56,360),(60,60,360),(60,61,310),(65,65,310),(65,66,260),(70,70,260),(71,70,210)):
            self.assertEqual(rt(ret_fixture(ps=[pension(age=age,joint=other)]))["pensions"]["contract:p1"]["table_periods"],n)
    def test_prior_monthly_not_recomputed(self):
        r=rt(ret_fixture(ps=[pension(start="2024-01-01")],po=[popen(monthly="99.99")]))
        l=r["pensions"]["contract:p1"]["line_candidates"];self.assertNotIn("3",l)
        self.assertEqual(l["8"],"1199.88");self.assertEqual(l["10"],"2399.88")
    def test_last_basis_recovery(self):
        r=rt(ret_fixture(ps=[pension(start="2024-01-01")],po=[popen(recovered="25500")]))
        l=r["pensions"]["contract:p1"]["line_candidates"];self.assertEqual(l["8"],"500.00");self.assertEqual(l["11"],"0.00")
    def test_mixed_pensions(self):
        l=rlines(ret_fixture(ds=[dist("pension_fully_taxable","10000","1000"),dist("pension_rollover","50000")],ps=[pension(wh="2000")]))
        self.assertEqual(l["1040.5a"],"84000.00");self.assertEqual(l["1040.5b"],"32800.00");self.assertEqual(l["1040.25b.retirement_component"],"3000.00")

class RetirementGuards(unittest.TestCase):
    def reject(self,p):
        with self.assertRaises(WorkpaperError):rt(p)
    def test_stale(self):
        c,p=ret_fixture();h=dict(current=digest(c),prior=digest(p));c["revision_id"]="new"
        with self.assertRaises(WorkpaperError):retirement(c,p,h)
    def test_prior_identity(self):p=ret_fixture();p[1]["client_id"]="wrong";self.reject(p)
    def test_prior_revision(self):p=ret_fixture();p[1]["revision_id"]="wrong";self.reject(p)
    def test_wrong_year(self):p=ret_fixture();p[0]["tax_year"]=2026;self.reject(p)
    def test_prior_basis_explicit(self):p=ret_fixture();p[1]["ira_basis"]=[];self.reject(p)
    def test_duplicate_distribution(self):d=dist("traditional_cash","1000");self.reject(ret_fixture(ds=[d,d]))
    def test_duplicate_account(self):d=bal("1000");self.reject(ret_fixture(bs=[d,d]))
    def test_overwithholding(self):self.reject(ret_fixture(ds=[dist("traditional_cash","1000","1001")]))
    def test_partial_conversion_not_supported(self):self.reject(ret_fixture(ds=[dist("traditional_conversion","1000","1")]))
    def test_age_contribution_cap(self):self.reject(ret_fixture(cs=[contribution("7000.01")],age50=False))
    def test_contribution_deadline(self):
        p=ret_fixture(cs=[contribution("1","2026-04-15")]);p[0]["contributions"][0]["paid_date"]="2026-04-16";self.reject(p)
    def test_missing_no_circular_review(self):p=ret_fixture();p[0]["no_circular_ira_deduction_reviewed"]=False;self.reject(p)
    def test_full_conversion_basis_excess(self):self.reject(ret_fixture(opening={"p1":"5000"},ds=[dist("traditional_conversion","4000")]))
    def test_missing_contract_opening(self):self.reject(ret_fixture(ps=[pension(start="2024-01-01")]))
    def test_prior_contract_not_reported(self):self.reject(ret_fixture(po=[popen()]))
    def test_payment_months(self):self.reject(ret_fixture(ps=[pension(start="2025-12-01",months=2)]))
    def test_prior_cost_mismatch(self):self.reject(ret_fixture(ps=[pension(start="2024-01-01")],po=[popen(cost="25000")]))
    def test_independent_control_mismatch(self):p=ret_fixture();p[0]["controls"][0]["totals"]["year_end_value"]="1";self.reject(p)
    def test_no_post(self):
        p=ret_fixture(ds=[dist("traditional_cash","1000")]);old=copy.deepcopy(p);r=rt(p)
        self.assertEqual(p,old);self.assertEqual(json.loads(json.dumps(r)),r)
        self.assertFalse(r["can_finalize"]);self.assertFalse(r["can_file"]);self.assertFalse(r["can_efile"])

class SocialSecurity(unittest.TestCase):
    def test_single_base(self):self.assertEqual(ss("20000","15000")["taxable_benefits"],"0.00")
    def test_single_first_band(self):self.assertEqual(ss("20000","20000")["taxable_benefits"],"2500.00")
    def test_single_second_threshold(self):self.assertEqual(ss("20000","24000")["taxable_benefits"],"4500.00")
    def test_single_second_band(self):self.assertEqual(ss("20000","30000")["taxable_benefits"],"9600.00")
    def test_cap(self):self.assertEqual(ss("20000","100000")["taxable_benefits"],"17000.00")
    def test_joint(self):self.assertEqual(ss("30000","30000","mfj")["taxable_benefits"],"6850.00")
    def test_other_statuses(self):
        for s in ("hoh","qss"):self.assertEqual(ss("20000","30000",s)["taxable_benefits"],"9600.00")
    def test_mfs_together(self):self.assertEqual(ss("20000","0","mfs")["taxable_benefits"],"8500.00")
    def test_mfs_apart(self):
        r=ss("20000","30000","mfs",apart=True);self.assertEqual(r["taxable_benefits"],"9600.00");self.assertTrue(r["line6d_apart_candidate"])
    def test_tax_exempt_interest(self):self.assertEqual(ss("20000","20000",taxex="4000")["taxable_benefits"],"4500.00")
    def test_adjustments(self):self.assertEqual(ss("20000","20000",adj="5000")["taxable_benefits"],"0.00")
    def test_negative_other(self):self.assertEqual(ss("20000","-20000")["taxable_benefits"],"0.00")
    def test_benefit_half_cap_first_band(self):self.assertEqual(ss("1000","33000")["taxable_benefits"],"500.00")
    def test_no_social_security(self):self.assertEqual(ss("0","100000")["taxable_benefits"],"0.00")

def income_fixture(ret=None,pay=None,status="single",vals=None,adjust=None,benefits="20000",withhold="0",expected_ss="0"):
    ret=ret if ret is not None else ret_fixture(status)
    pay=pay if pay is not None else payroll_fixture(status)
    v=dict.fromkeys(INCOME,0);v.update({k:cents(n,True) for k,n in (vals or {}).items()})
    a=dict.fromkeys(ADJUST,0);a.update({k:cents(n) for k,n in (adjust or {}).items()})
    rr=rt(ret);pp=payroll(pay,digest(pay))
    # Build explicit controls with separately expected SS amount.
    lv=dict(v)
    for k in ("4a","4b","5a","5b"):lv[k]=cents(rr["return_line_candidates"]["1040."+k])
    lv["6a"]=cents(benefits,True);lv["6b"]=cents(expected_ss)
    lv["9"]=sum(lv[k] for k in ("1z","2b","3b","4b","5b","6b","7a","8"))
    av=dict(a);av["15"]=cents(pp["return_line_candidates"]["schedule1.15"]);av["26"]=sum(av.values())
    lv["10"]=av["26"];lv["11a"]=lv["9"]-lv["10"];lv["11b"]=lv["11a"]
    controls={**lv,**{"s1."+k:n for k,n in av.items()},
        "25b.retirement_and_ss":cents(withhold)+cents(rr["return_line_candidates"]["1040.25b.retirement_component"])}
    r=dict(schema="taxora/reviewed-income/1",tax_year=2025,client_id="demo",revision_id="r1",filing_status=status,
        mfs_lived_apart_all_year=False,
        income_lines=[dict(line=k,amount=usd(n),source_document_id="income:"+k,reviewed=True) for k,n in v.items()],
        adjustments=[dict(line=k,amount=usd(n),source_document_id="adjust:"+k,reviewed=True) for k,n in a.items()],
        benefits=[dict(document_id="ss1",owner_id="p1",kind="SSA-1099",net_benefits_box5=benefits,federal_withholding=withhold,reviewed=True)],
        controls=dict(source_document_id="income-control",totals={k:usd(n) for k,n in controls.items()},reviewed=True),
        scope_reviewed=True,no_ira_social_security_interaction_reviewed=True,no_lump_sum_election_reviewed=True)
    return r,ret[0],ret[1],pay
def ipins(t):return dict(zip(("income","retirement","retirement_prior","payroll"),map(digest,t)))
def ir(t):return income(*t,ipins(t))

class IncomeChain(unittest.TestCase):
    def test_retirement_agi(self):
        ret=ret_fixture(opening={"p1":"10000"},ds=[dist("traditional_cash","20000","1000")],bs=[bal("80000")],ps=[pension(gross="12000",wh="500")])
        t=income_fixture(ret=ret,vals={"2a":"1000","2b":"2000","3a":"500","3b":"1000"},benefits="20000",withhold="1000",expected_ss="11130")
        # Other 31,800; provisional 42,800; 4,500+85%*8,800=11,980.
        t[0]["controls"]["totals"]["6b"]="11980.00"
        for k in ("9","11a","11b"):t[0]["controls"]["totals"][k]="43780.00"
        r=ir(t);self.assertEqual(r["1040_line_candidates"]["11a"],"43780.00")
        self.assertEqual(r["withholding_candidates"]["1040.25b.retirement_and_ss_component"],"2500.00")
    def test_student_interest_excluded_from_ss_adjustments(self):
        r=ir(income_fixture(vals={"2b":"20000"},adjust={"21":"2000"},expected_ss="2500"))
        self.assertEqual(r["social_security"]["line_candidates"]["6"],"0.00")
        self.assertEqual(r["1040_line_candidates"]["11a"],"20500.00")
    def test_half_se_adjustment(self):
        p=payroll_fixture(aa=[business("c","p1","20000")])
        # SE 18,470 * 15.3% = 2,825.91, half=1,412.96.
        # 30,000 - 1,412.96 - 25,000 = 3,587.04; taxable 1,793.52.
        t=income_fixture(pay=p,vals={"8":"20000"},expected_ss="1793.52")
        r=ir(t);self.assertEqual(r["schedule1_adjustment_candidates"]["15"],"1412.96")
        self.assertEqual(r["1040_line_candidates"]["11a"],"20380.56")
    def test_tax_exempt_and_qualified_not_double(self):
        r=ir(income_fixture(vals={"2a":"10000","2b":"10000","3b":"1000","3a":"500"},expected_ss="3000"))
        self.assertEqual(r["1040_line_candidates"]["9"],"14000.00")
    def test_negative_income(self):
        r=ir(income_fixture(vals={"8":"-10000"},benefits="0"))
        self.assertEqual(r["1040_line_candidates"]["11a"],"-10000.00")
    def test_mfs_apart(self):
        t=income_fixture(status="mfs",vals={"2b":"20000"},expected_ss="2500");t[0]["mfs_lived_apart_all_year"]=True
        self.assertTrue(ir(t)["social_security"]["line6d_apart_candidate"])
    def test_deduction_bridge(self):
        t=income_fixture(vals={"2b":"20000"},expected_ss="2500")
        d=deduction_fixture("single","22500");d["client_id"]="demo"
        r=calculate_with_deductions(*t,d,{**ipins(t),"deductions":digest(d)})
        self.assertEqual(r["income_before_qbi_unfloored"],"6750.00")
    def test_deduction_agi_mismatch(self):
        t=income_fixture(vals={"2b":"20000"},expected_ss="2500")
        d=deduction_fixture("single","22501");d["client_id"]="demo"
        with self.assertRaises(WorkpaperError):calculate_with_deductions(*t,d,{**ipins(t),"deductions":digest(d)})
    def test_duplicate_control_line(self):
        t=income_fixture();t[0]["income_lines"].append(t[0]["income_lines"][0])
        with self.assertRaises(WorkpaperError):ir(t)
    def test_missing_adjustment(self):
        t=income_fixture();t[0]["adjustments"].pop()
        with self.assertRaises(WorkpaperError):ir(t)
    def test_bad_qualified_dividend(self):
        t=income_fixture(vals={"3a":"1"})
        with self.assertRaises(DiagnosticError) as ctx:ir(t)
        self.assertEqual(ctx.exception.diagnostic.form,"Form 1040")
    def test_bad_capital_loss(self):
        t=income_fixture(vals={"7a":"-3001"})
        with self.assertRaises(WorkpaperError):ir(t)
    def test_negative_benefit_special_scope(self):
        t=income_fixture(benefits="-100")
        with self.assertRaises(WorkpaperError):ir(t)
    def test_prior_lump_sum_review(self):
        t=income_fixture();t[0]["no_lump_sum_election_reviewed"]=False
        with self.assertRaises(WorkpaperError):ir(t)
    def test_control_mismatch(self):
        t=income_fixture();t[0]["controls"]["totals"]["11a"]="1"
        with self.assertRaises(WorkpaperError):ir(t)
    def test_cross_owner_ss(self):
        t=income_fixture();t[0]["benefits"][0]["owner_id"]="spouse"
        with self.assertRaises(WorkpaperError):ir(t)
    def test_cross_revision(self):
        t=income_fixture();t[3]["revision_id"]="other"
        with self.assertRaises(DiagnosticError) as ctx:ir(t)
        self.assertEqual(ctx.exception.diagnostic.form,"Form 1040")
