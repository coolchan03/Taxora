import copy,unittest
from taxora.individual_schedule_a import calculate,calculate_with_deductions,CONTROL_FIELDS,digest,cents,usd,WorkpaperError
from test_individual_deductions import req as deduction_fixture

def expense(cat,paid,refund="0",other="0",name=None,doc=None):
    name=name or cat
    return dict(item_id=name,source_document_id=doc or "doc:"+name,category=cat,
        eligible_paid=paid,reimbursement=refund,deducted_elsewhere=other,reviewed=True)

def loan(cat="post2017",balance="750000",interest="30000",other="0",points="0",pother="0",name="loan1"):
    return dict(loan_id=name,source_document_id="mort:"+name,debt_category=cat,average_balance=balance,
       interest_1098=interest,interest_other=other,points_1098=points,points_other=pother,reviewed=True)

def vintage(year,amount,name=None):
    name=name or str(year)
    return dict(carry_id=name,origin_year=year,amount=amount,source_document_id="carry:"+name,reviewed=True)

def fixture(agi="100000",status="single",expenses=(),mortgages=(),prior=(),election="state_income",itemize=True):
    totals=dict.fromkeys(CONTROL_FIELDS,0)
    for r in expenses: totals[r["category"]]+=cents(r["eligible_paid"])-cents(r["reimbursement"])-cents(r["deducted_elsewhere"])
    for r in mortgages:
        totals["average_debt"]+=cents(r["average_balance"])
        for k in ("interest_1098","interest_other","points_1098","points_other"):totals[k]+=cents(r[k])
    totals["prior_charity"]=sum(cents(r["amount"]) for r in prior)
    a=dict(schema="taxora/reviewed-schedule-a/1",tax_year=2025,client_id="c1",revision_id="r1",
        filing_status=status,agi=agi,magi=agi,tax_election=election,itemize=itemize,scope_reviewed=True,
        expenses=list(expenses),mortgages=list(mortgages),prior_revision_id="r0",
        controls=dict(source_document_id="independent:totals",reviewed=True,totals={k:usd(v) for k,v in totals.items()}))
    p=dict(schema="taxora/reviewed-charity-opening/1",tax_year=2024,client_id="c1",revision_id="r0",
        filing_status=status,reviewed=True,cash60_vintages=list(prior))
    return a,p

def pins(a,p):return dict(current=digest(a),prior=digest(p))
def run(pair):a,p=pair;return calculate(a,p,pins(a,p))
def lines(pair):return run(pair)["line_candidates"]

class ScheduleAArithmetic(unittest.TestCase):
    def test_empty_explicit(self):self.assertEqual(lines(fixture())["17"],"0.00")
    def test_medical_floor_net(self):
        l=lines(fixture(expenses=[expense("medical","15000","2000","1000")]))
        self.assertEqual((l["1"],l["3"],l["4"]),("12000.00","7500.00","4500.00"))
    def test_medical_below_floor(self):self.assertEqual(lines(fixture(expenses=[expense("medical","7499.99")]))["4"],"0.00")
    def test_zero_agi(self):self.assertEqual(lines(fixture("0",expenses=[expense("medical","2000")]))["4"],"2000.00")
    def test_income_sales_elections(self):
        exp=[expense("state_income","3000"),expense("sales_actual","5000"),expense("sales_table","4500"),expense("real_estate","2000")]
        for choice,n in (("state_income","5000.00"),("sales_actual","7000.00"),("sales_table","6500.00")):
            r=run(fixture(expenses=exp,election=choice))
            self.assertEqual(r["line_candidates"]["5e"],n)
            self.assertEqual(r["sales_tax_election"],choice!="state_income")
    def test_salt_full_cap(self):
        self.assertEqual(lines(fixture("500000",expenses=[expense("state_income","55000")]))["5e"],"40000.00")
    def test_salt_phaseout(self):
        for agi,expected in (("510000","37000.00"),("550000","25000.00"),("600000","10000.00"),("700000","10000.00")):
            self.assertEqual(lines(fixture(agi,expenses=[expense("state_income","60000")]))["5e"],expected)
    def test_mfs_salt_half_after_phaseout(self):
        for agi,expected in (("250000","20000.00"),("260000","18500.00"),("300000","12500.00"),("350000","5000.00"),("400000","5000.00")):
            self.assertEqual(lines(fixture(agi,"mfs",[expense("state_income","60000")]))["5e"],expected)
    def test_low_tax_not_raised_to_floor(self):self.assertEqual(lines(fixture("700000",expenses=[expense("state_income","2000")]))["5e"],"2000.00")
    def test_property_tax_net(self):
        l=lines(fixture(expenses=[expense("real_estate","10000","1000","3000"),expense("personal_property","500")]))
        self.assertEqual((l["5b"],l["5c"],l["7"]),("6000.00","500.00","6500.00"))
    def test_mortgage_at_cap(self):
        r=run(fixture(mortgages=[loan()]))
        self.assertEqual(r["line_candidates"]["8e"],"30000.00")
        self.assertEqual(r["mortgage"]["ratio"],"1.000")
    def test_new_mortgage_limited(self):
        r=run(fixture(mortgages=[loan(balance="1000000",interest="40000",points="4000")]))
        self.assertEqual(r["mortgage"]["ratio"],"0.750")
        self.assertEqual(r["line_candidates"]["8a"],"33000.00")
        self.assertEqual(r["mortgage"]["nondeductible_interest_points"],"11000.00")
    def test_old_mortgage_limit(self):
        self.assertEqual(lines(fixture(mortgages=[loan("pre2017","1250000","50000")]))["8a"],"40000.00")
    def test_old_and_new_combined_cap(self):
        r=run(fixture(mortgages=[loan("pre2017","600000","24000",name="old"),loan("post2017","400000","16000",name="new")]))
        self.assertEqual(r["mortgage"]["table1_lines"]["11"],"750000.00")
        self.assertEqual(r["line_candidates"]["8e"],"30000.00")
    def test_old_above_new_cap(self):
        r=run(fixture(mortgages=[loan("pre2017","900000","45000",name="old"),loan("post2017","100000","5000",name="new")]))
        self.assertEqual(r["mortgage"]["table1_lines"]["11"],"900000.00")
        self.assertEqual(r["line_candidates"]["8e"],"45000.00")
    def test_grandfathered(self):
        r=run(fixture(mortgages=[loan("grandfathered","1200000","50000")]))
        self.assertEqual(r["line_candidates"]["8e"],"50000.00")
    def test_mfs_mortgage(self):
        self.assertEqual(lines(fixture(status="mfs",mortgages=[loan(balance="500000",interest="20000")]))["8a"],"15000.00")
    def test_mortgage_points_and_not_reported(self):
        l=lines(fixture(mortgages=[loan(balance="1000000",interest="20000",other="20000",points="1000",pother="3000")]))
        self.assertEqual((l["8a"],l["8b"],l["8c"],l["8e"]),("15750.00","15000.00","2250.00","33000.00"))
    def test_three_decimal_rounding(self):
        r=run(fixture(mortgages=[loan(balance="900000",interest="30000")]))
        self.assertEqual(r["mortgage"]["ratio"],"0.833");self.assertEqual(r["line_candidates"]["8a"],"24990.00")
    def test_cash_charity_current_limit(self):
        r=run(fixture(expenses=[expense("cash_charity60","75000")]))
        self.assertEqual(r["line_candidates"]["11"],"60000.00")
        self.assertEqual(r["charity"]["current_excess"],"15000.00")
    def test_carryover_current_first_oldest_first(self):
        r=run(fixture(expenses=[expense("cash_charity60","50000")],prior=[vintage(2024,"7000"),vintage(2021,"9000"),vintage(2020,"3000")]))
        self.assertEqual(r["line_candidates"]["13"],"10000.00")
        self.assertEqual([x["used_if_itemized"] for x in r["charity"]["detail"]],["3000.00","7000.00","0.00"])
        self.assertEqual([x["amount"] for x in r["charity"]["next_year_if_itemized_unreviewed"]],["2000.00","7000.00"])
    def test_carryover_expiration(self):
        r=run(fixture(expenses=[expense("cash_charity60","59000")],prior=[vintage(2020,"2000"),vintage(2024,"5000")]))
        self.assertEqual(r["charity"]["expired_after_2025_if_itemized"],"1000.00")
        self.assertEqual(len(r["charity"]["next_year_if_itemized_unreviewed"]),1)
    def test_standard_carryover_not_admitted(self):
        r=run(fixture(itemize=False,prior=[vintage(2024,"1000")]))
        self.assertEqual(r["charity"]["carryout_admission"],"unsupported_standard_deduction_continuity")
    def test_investment_interest_reviewed(self):
        self.assertEqual(lines(fixture(expenses=[expense("investment_interest_allowed","2500")]))["9"],"2500.00")
    def test_combined_return(self):
        r=run(fixture(expenses=[expense("medical","12000"),expense("state_income","15000"),expense("real_estate","12000"),expense("cash_charity60","8000"),expense("investment_interest_allowed","1000")],mortgages=[loan(balance="1000000",interest="40000")]))
        self.assertEqual(r["line_candidates"]["17"],"70500.00")
        self.assertFalse(r["can_file"])
    def test_casualty_loss_line16_from_form4684_section_b(self):
        from decimal import Decimal
        from taxora.form4684_section_b import casualty, part2
        loss=casualty([dict(basis="2000", totally_destroyed=True, held="short", kind="income_producing",
                            reimbursement="0", fmv_before="0", fmv_after="0", reviewed=True)])
        b=part2([loss])
        a,p=fixture("100000",expenses=[expense("state_income","5000")])
        r=calculate(a,p,pins(a,p),casualty_loss=b)
        self.assertEqual((r["line_candidates"]["7"],r["line_candidates"]["16"],r["line_candidates"]["17"]),
                         ("5000.00","2000.00","7000.00"))
        self.assertEqual(r["casualty_loss_line16"],"2000.00")
        for raw in ({"to_schedule_a_line_16":Decimal("-1")},{"to_schedule_a_line_16":Decimal("1.005")},{"x":"1"}):
            with self.assertRaises(WorkpaperError):calculate(a,p,pins(a,p),casualty_loss=raw)
    def test_no_input_mutation(self):
        f=fixture();before=copy.deepcopy(f);run(f);self.assertEqual(f,before)

class Guards(unittest.TestCase):
    def reject(self,f):
        with self.assertRaises(WorkpaperError):run(f)
    def test_wrong_year(self):f=fixture();f[0]["tax_year"]=2026;self.reject(f)
    def test_stale_digest(self):
        a,p=fixture();h=pins(a,p);a["agi"]="2"
        with self.assertRaises(WorkpaperError):calculate(a,p,h)
    def test_wrong_prior_identity(self):f=fixture();f[1]["client_id"]="other";self.reject(f)
    def test_wrong_prior_revision(self):f=fixture();f[1]["revision_id"]="other";self.reject(f)
    def test_changed_status(self):f=fixture();f[1]["filing_status"]="mfj";self.reject(f)
    def test_missing_review(self):f=fixture();f[0]["scope_reviewed"]=1;self.reject(f)
    def test_magi_below_agi(self):f=fixture();f[0]["magi"]="99999.99";self.reject(f)
    def test_foreign_exclusions_raise_salt_worksheet_line4(self):
        # i1040sca 2025 SALT worksheet: line 4 = AGI 450,000 + line 3e 100,000 = 550,000;
        # 6 = 50,000; 7 = 15,000; 8 = 25,000 -> 5e 25,000 (AGI alone would give 40,000).
        a,p=fixture("450000",expenses=[expense("state_income","60000")]);a["magi"]="550000"
        r=run((a,p))
        self.assertEqual(r["line_candidates"]["5e"],"25000.00")
        self.assertEqual(r["line_candidates"]["3"],"33750.00")
        self.assertEqual((r["salt"]["line3e_exclusions"],r["salt"]["line4"]),("100000.00","550000.00"))
    def test_negative_agi(self):self.reject(fixture("-100"))
    def test_wrong_election(self):self.reject(fixture(election="both"))
    def test_duplicate_expense(self):
        r=expense("medical","100");self.reject(fixture(expenses=[r,r]))
    def test_duplicate_source_category(self):
        self.reject(fixture(expenses=[expense("medical","100",name="x",doc="same"),expense("medical","100",name="y",doc="same")]))
    def test_reimbursement_excess(self):
        f=fixture(expenses=[expense("medical","100")]);f[0]["expenses"][0]["reimbursement"]="101";self.reject(f)
    def test_table_already_net(self):self.reject(fixture(expenses=[expense("sales_table","100","1")]))
    def test_multiple_investment_totals(self):self.reject(fixture(expenses=[expense("investment_interest_allowed","100"),expense("investment_interest_allowed","200",name="second")]))
    def test_state_refund_needs_review(self):self.reject(fixture(expenses=[expense("state_income","100","1")]))
    def test_mortgage_unknown_type(self):self.reject(fixture(mortgages=[loan("mixed")]))
    def test_duplicate_mortgage(self):
        r=loan();self.reject(fixture(mortgages=[r,r]))
    def test_duplicate_carryover(self):
        r=vintage(2024,"100");self.reject(fixture(prior=[r,r]))
    def test_expired_carryover(self):self.reject(fixture(prior=[vintage(2019,"100")]))
    def test_future_carryover(self):self.reject(fixture(prior=[vintage(2025,"100")]))
    def test_control_mismatch(self):f=fixture();f[0]["controls"]["totals"]["medical"]="1";self.reject(f)
    def test_control_circular(self):
        f=fixture(expenses=[expense("medical","1")]);f[0]["controls"]["source_document_id"]="doc:medical";self.reject(f)
    def test_other_unknown_field(self):f=fixture();f[0]["extra"]=0;self.reject(f)

class DeductionBridge(unittest.TestCase):
    def bound(self,method="itemized",status="single",value="20000"):
        a,p=fixture(status=status,expenses=[expense("state_income",value)],itemize=method=="itemized")
        d=deduction_fixture(status,"100000")
        d["standard"]["method"]=method;d["standard"]["itemized_allowed"]=value
        return a,p,d
    def call(self,triple):
        a,p,d=triple;return calculate_with_deductions(a,p,d,{**pins(a,p),"deductions":digest(d)})
    def test_itemized(self):
        r=self.call(self.bound());self.assertEqual(r["return_line_candidates"]["1040.12e"],"20000.00")
        self.assertFalse(r["schedule_a"]["line18_election_candidate"])
    def test_standard_not_automatic(self):
        r=self.call(self.bound("standard"));self.assertEqual(r["return_line_candidates"]["1040.12e"],"15750.00")
    def test_voluntary_lower_itemization(self):
        r=self.call(self.bound(value="10000"));self.assertTrue(r["schedule_a"]["line18_election_candidate"])
    def test_mfs_forced_itemization(self):
        t=self.bound("standard","mfs","10000");t[2]["standard"]["mfs_spouse_itemizes"]=True
        with self.assertRaises(WorkpaperError):self.call(t)
    def test_amount_mismatch(self):
        t=self.bound();t[2]["standard"]["itemized_allowed"]="19999"
        with self.assertRaises(WorkpaperError):self.call(t)
    def test_election_mismatch(self):
        t=self.bound();t[2]["standard"]["method"]="standard"
        with self.assertRaises(WorkpaperError):self.call(t)
    def test_revision_mismatch(self):
        t=self.bound();t[2]["revision_id"]="other"
        with self.assertRaises(WorkpaperError):self.call(t)
    def test_income_mismatch(self):
        t=self.bound();t[2]["agi"]=t[2]["magi"]="100001"
        with self.assertRaises(WorkpaperError):self.call(t)

class ScheduleAYearTests(unittest.TestCase):
    def test_combined_propagates_provisional_salt(self):
        a,p=fixture(expenses=[expense("state_income","45000")])
        a["tax_year"],p["tax_year"]=2026,2025
        d=deduction_fixture("single","100000")
        d["tax_year"]=2026
        d["standard"].update(method="itemized",itemized_allowed="40400")
        result=calculate_with_deductions(a,p,d,{**pins(a,p),"deductions":digest(d)})
        self.assertEqual(result["return_line_candidates"]["1040.12e"],"40400.00")
        self.assertTrue(result["provisional_2026"])
        self.assertFalse(result["can_file"] or result["can_efile"])

    def test_vintage_window_uses_declared_year(self):
        for year in (2020,2021,2025,2026):
            a,p=fixture(prior=[vintage(year,"100")])
            a["tax_year"],p["tax_year"]=2026,2025
            if year in (2020,2026):
                with self.assertRaises(WorkpaperError):
                    run((a,p))
            else:
                self.assertEqual(run((a,p))["line_candidates"]["14"],"100.00")
