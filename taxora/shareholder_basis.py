"""Reviewed 2025 Form 7203 single-block / single-formal-note calculation.
No special elections, stock dispositions, noncash contributions, open-account
debt, multiple notes, or final deduction/filing authorization.
"""
from fractions import Fraction
from .individual_payroll import WorkpaperError, shape, ident, reviewed, cents, usd, digest, rows, rate, guided
from .scorp_allocation import _allocate
from .source_registry import require_verified

VERSION="2025.US.7203.single-block-formal-note.1"
SCHEMA="taxora/reviewed-shareholder-basis/1"
RESULT_SCHEMA="taxora/shareholder-basis-workpaper/1"
SOURCES={"form":"https://www.irs.gov/pub/irs-prior/f7203--2025.pdf","instructions":"https://www.irs.gov/instructions/i7203",
         "basis":"https://www.irs.gov/businesses/small-businesses-self-employed/s-corporation-stock-and-debt-basis"}
SCOPE=("calendar_s_corp_all_year","individual_uniform_stock_block_no_dispositions",
       "ordinary_order_no_1367_election","cash_contributions_distributions_reviewed",
       "no_aep_ptep_special_basis_adjustments","complete_normalized_k1_reviewed",
       "taxable_income_reporting_reviewed","prior_basis_and_suspensions_reviewed",
       "loss_character_and_cash_charity_reviewed","at_most_one_direct_formal_note_no_refinance")
INCOME=("3a","3b","3c","3d","3e","3f","3g","3h","3i","3j","3k","3l","3m")
LOSS=tuple(str(i) for i in range(35,47))
SUPPORTED_LOSS=frozenset(("35","36","37","38","39","40","41","42","43","45"))
ROOT=("schema","tax_year","client_id","issuer_id","return_id","revision_id","scope","opening_year",
      "opening_stock_basis","capital_contributions","income","distributions","nondeductible_expenses",
      "loan","loss_items","controls")
AMOUNT=("amount","source_id","reviewed")
LOAN=("note_id","opening_principal","opening_basis","new_principal","principal_repayments","closing_principal")
ITEM=("loss_id","line","activity_id","character_id","current","carryin")
CONTROLS=("current_by_line","prior_by_line","income_total","distributions","nondeductible_expenses","principal_repayments")

def _amount(record):
    shape(record,AMOUNT); reviewed(record["reviewed"]); ident(record["source_id"])
    return cents(record["amount"])

def _money_map(record,keys):
    shape(record,keys)
    return {k:_amount(record[k]) for k in keys}

def _loss_share(capacity, amounts):
    total=sum(amounts.values())
    if capacity>=total:return dict(amounts)
    return _allocate(capacity,{k:Fraction(n,total) for k,n in amounts.items() if n}) | {
        k:0 for k,n in amounts.items() if not n}

def _result(q,h,checks,diagnostics,p1,p2,p3,outputs):
    form_source=require_verified("f7203",2025)
    diagnostics.extend([
        {"code":"7203.FURTHER_LIMITATIONS_REQUIRED","severity":"critical",
         "message":"Basis eligibility is not final deductibility; at-risk, passive, excess business loss and item-specific limits remain."},
        {"code":"7203.REVIEW_ONLY","severity":"critical",
         "message":"Partial Form 7203 calculation; government rounding, capital gain character and filing require review."}])
    return {"schema":RESULT_SCHEMA,"version":VERSION,"tax_year":2025,
            **{k:q[k] for k in ("client_id","issuer_id","return_id","revision_id")},
            "input_digest":h,"controls":checks,"component_reconciled":p1 is not None,
            "part_i":None if p1 is None else {k:usd(n) for k,n in p1.items()},
            "part_ii":None if p2 is None else {k:usd(n) for k,n in p2.items()},
            "part_iii":None if p3 is None else {k:{c:usd(n) for c,n in v.items()} for k,v in p3.items()},
            "outputs":outputs,"diagnostics":diagnostics,"sources":{**SOURCES,"form_sha256":form_source.sha256,
                "instructions_revision_note":"The IRS instructions page currently serves the December 2022 revision; this workpaper does not claim 2025 instruction-specific coverage."},
            "can_finalize":False,"can_file":False,"can_efile":False}

def calculate(q,expected_digest):
    form_source=require_verified("f7203",2025)
    shape(q,ROOT)
    if q["schema"]!=SCHEMA or type(q["tax_year"]) is not int or q["tax_year"]!=2025:
        raise guided("Form 7203", "Schema and tax year",
            "Only reviewed 2025 calendar-year shareholder basis is supported.",
            "Use the shareholder basis schema with tax_year 2025.")
    if type(expected_digest) is not str or digest(q)!=expected_digest:
        raise guided("Form 7203", "Source digest",
            "Reviewed shareholder basis digest mismatch.",
            "Recompute the digest from the reviewed request, or restore the request that matches it.")
    for key in ("client_id","issuer_id","return_id","revision_id"):ident(q[key])
    if type(q["opening_year"]) is not int or q["opening_year"]!=2024:
        raise guided("Form 7203", "Opening basis",
            "Explicit preceding-year opening basis evidence required.",
            "Supply opening basis evidence with opening_year 2024.")
    shape(q["scope"],SCOPE)
    for k in SCOPE:reviewed(q["scope"][k])
    start=_amount(q["opening_stock_basis"]); capital=_amount(q["capital_contributions"])
    income=_money_map(q["income"],INCOME)
    dist=_amount(q["distributions"]); nd=_amount(q["nondeductible_expenses"])
    controls=q["controls"];shape(controls,CONTROLS)
    ca=_money_map(controls["current_by_line"],LOSS);cb=_money_map(controls["prior_by_line"],LOSS)
    if any(ca[k] or cb[k] for k in set(LOSS)-SUPPORTED_LOSS):
        raise guided("Form 7203", "Loss categories",
            "Unsupported loss or deduction category requires separate treatment.",
            "Figure the unsupported loss or deduction categories outside this workpaper.")
    items={};aa=dict.fromkeys(LOSS,0);bb=dict.fromkeys(LOSS,0)
    for item in rows(q["loss_items"]):
        shape(item,ITEM)
        key,act,char=(ident(item[k]) for k in ("loss_id","activity_id","character_id"))
        line=item["line"]
        if type(line) is not str or line not in SUPPORTED_LOSS or key in items:
            raise guided("Form 7203", "Loss items",
                "Unique supported loss item required.",
                "List each supported loss line once.")
        current,carry=_amount(item["current"]),_amount(item["carryin"])
        if not current and not carry:
            raise guided("Form 7203", "Loss items",
                "Omit zero loss items; reviewed controls preserve explicit zero.",
                "Remove loss items that have zero current and carryin amounts.")
        items[key]=(line,act,char,current,carry,item["current"]["source_id"],item["carryin"]["source_id"])
        aa[line]+=current;bb[line]+=carry
    # These are reviewed net categories, not independently netted gross K-1 boxes.
    for gain,loss in (("3a","35"),("3b","36"),("3c","37"),("3g","38"),("3h","39"),("3i","40")):
        if income[gain] and aa[loss]:raise guided("Form 7203", "Income and loss lines",
                                         "Conflicting net income and loss classifications.",
                                         "Report only the net income or the net loss for each category.")
    loan=q["loan"];op=ob=new=rep=end=0
    if loan is not None:
        shape(loan,LOAN);ident(loan["note_id"])
        op,ob,new,rep,end=(_amount(loan[k]) for k in LOAN[1:])
        if ob>op or (op and new) or rep>op+new or not op+new:
            raise guided("Form 7203", "Part II debt basis",
                "Invalid formal note or unsupported advance to an existing note.",
                "Check the loan face, basis, advance and repayment amounts for the single formal note.")
    checks={};diagnostics=[]
    def control(key,computed,independent,source):
        diff=computed-independent
        checks[key]={"calculated":usd(computed),"reviewed":usd(independent),"difference":usd(diff),"source_id":source}
        if diff:diagnostics.append({"code":"7203.SOURCE_MISMATCH","severity":"critical","field":key,
                "difference":usd(diff),"message":"Review independently supplied basis source control."})
    for line in LOSS:
        control("7203."+line+".a",aa[line],ca[line],controls["current_by_line"][line]["source_id"])
        control("7203."+line+".b",bb[line],cb[line],controls["prior_by_line"][line]["source_id"])
    for k,n in (("income_total",sum(income.values())),("distributions",dist),
                ("nondeductible_expenses",nd),("principal_repayments",rep)):
        control(k,n,_amount(controls[k]),controls[k]["source_id"])
    if loan is not None:control("7203.20",op+new-rep,end,loan["closing_principal"]["source_id"])
    if diagnostics:return _result(q,expected_digest,checks,diagnostics,None,None,None,None)
    total_income=sum(income.values())
    totals={k:v[3]+v[4] for k,v in items.items()};all_losses=sum(totals.values())
    before=start+capital+total_income
    after=max(0,before-dist);dist_gain=max(0,dist-before)
    stock_capacity=max(0,after-nd)
    restoration=min(op-ob,max(0,total_income-dist-nd-all_losses))
    face=op+new;debt_pre=ob+new+restoration
    rep_basis=rate(rep,debt_pre,face) if face else 0
    debt_after=debt_pre-rep_basis
    debt_nd=min(debt_after,max(0,nd-after))
    debt_capacity=debt_after-debt_nd
    sl=_loss_share(stock_capacity,totals)
    remain={k:totals[k]-sl[k] for k in totals}
    dl=_loss_share(debt_capacity,remain)
    carry={k:remain[k]-dl[k] for k in remain}
    su,du=sum(sl.values()),sum(dl.values())
    se=stock_capacity-su-restoration;de=debt_capacity-du
    if se<0 or not 0<=de<=face-rep:raise guided("Form 7203", "Basis conservation",
                                       "Basis conservation failed.",
                                       "Check the capacity, loss and repayment amounts so basis stays within its limits.")
    p1={"1":start,"2":capital,**income,"4":total_income,"5":before,
        "6":dist,"7":after,"8a":nd,"8b":0,"8c":0,"9":nd,"10":stock_capacity,"11":su,
        "12":restoration,"13":0,"14":su+restoration,"15":se}
    p2={"16":op,"17":new,"18":face,"19":rep,"20":face-rep,"21":ob,"22":new,"23":restoration,
        "24":debt_pre,"26":rep_basis,"27":debt_after,"28":debt_nd,"29":debt_capacity,"30":du,
        "31":de,"32":rep,"33":rep_basis,"34":rep-rep_basis}
    p3={line:dict.fromkeys("abcde",0) for line in LOSS};detail=[]
    for key in sorted(items):
        line,act,char,current,prior,cs,ps=items[key]
        values={"a":current,"b":prior,"c":sl[key],"d":dl[key],"e":carry[key]}
        for col,n in values.items():p3[line][col]+=n
        detail.append({"loss_id":key,"line":line,"activity_id":act,"character_id":char,
                       "current_source_id":cs,"prior_source_id":ps,**{c:usd(n) for c,n in values.items()}})
    p3["47"]={c:sum(p3[l][c] for l in LOSS) for c in "abcde"}
    ratio=Fraction(debt_pre,face) if face else Fraction(0)
    outputs={"stock_basis_end":usd(se),"debt_basis_end":usd(de),
             "nondividend_distribution_capital_gain_candidate":usd(dist_gain),
             "formal_note_repayment_capital_gain_candidate":usd(rep-rep_basis),
             "basis_allowed_losses":usd(su+du),"basis_suspended_losses":usd(sum(carry.values())),
             "unabsorbed_nondeductible_expenses_not_carried":usd(max(0,nd-after-debt_nd)),
             "form7203_required_candidate":bool(dist or rep or su+du),
             "debt_repayment_ratio_exact":{"numerator":ratio.numerator,"denominator":ratio.denominator},
             "loss_items":detail}
    return _result(q,expected_digest,checks,diagnostics,p1,p2 if loan is not None else None,p3,outputs)
