"""2024 and 2025 ordinary Schedule A workpaper, using exact cents and reviewed inventories.

2024 differences (f1040sa--2024.pdf, i1040sca--2024.pdf, pinned): line 5e is the smaller of
line 5d or $10,000 ($5,000 MFS) with no MAGI worksheet; cash charity carryovers are from
2019-2023 and an unused 2019 amount expires after 2024. Medical 7.5% floor, the 60% cash limit
and the $750,000 / $1,000,000 mortgage debt limits are the same as 2025.

Pure acquisition/grandfathered mortgage debt only, current ordinary 60% cash
charity and reviewed same-category prior carryovers, reviewed allowed investment
interest, domestic ordinary AGI. No automatic eligibility classification, no
posting/filing. Cash-basis annual expense records are reviewed for timing,
deductibility, reimbursement, and no duplicated business or above-line deductions.
"""
from decimal import Decimal

from .individual_payroll import WorkpaperError,cents,usd,rate,digest,ident,reviewed,shape,rows, guided
from .individual_deductions import calculate as deductions
from . import provisional_2026

VERSION="2025.US.Schedule-A.reviewed.1"
SOURCES={"form":"https://www.irs.gov/pub/irs-prior/f1040sa--2025.pdf",
    "instructions":"https://www.irs.gov/instructions/i1040sca",
    "medical":"https://www.irs.gov/publications/p502",
    "mortgage":"https://www.irs.gov/publications/p936",
    "charity":"https://www.irs.gov/publications/p526"}
VERSION_2024="2024.US.Schedule-A.reviewed.1"
SOURCES_2024={"form":"https://www.irs.gov/pub/irs-prior/f1040sa--2024.pdf",
    "instructions":"https://www.irs.gov/pub/irs-prior/i1040sca--2024.pdf"}
STATUSES={"single","mfj","mfs","hoh","qss"}
CATEGORIES=("medical","state_income","sales_actual","sales_table","real_estate",
    "personal_property","cash_charity60","investment_interest_allowed")
MORTGAGE=("grandfathered","pre2017","post2017")
MONEY_FIELDS=("interest_1098","interest_other","points_1098","points_other")
CONTROL_FIELDS=(*CATEGORIES,*MONEY_FIELDS,"average_debt","prior_charity")
CURRENT=("schema","tax_year","client_id","revision_id","filing_status","agi","magi",
    "tax_election","itemize","scope_reviewed","expenses","mortgages","controls","prior_revision_id")
PRIOR=("schema","tax_year","client_id","revision_id","filing_status","reviewed","cash60_vintages")
EXPENSE=("item_id","source_document_id","category","eligible_paid","reimbursement",
    "deducted_elsewhere","reviewed")
LOAN=("loan_id","source_document_id","debt_category","average_balance",*MONEY_FIELDS,"reviewed")
VINTAGE=("carry_id","origin_year","amount","source_document_id","reviewed")

# The old name stays importable. 2026 now uses the 2025 Schedule A as a provisional placeholder
# (owner direction 2026-12-25); every 2026 result is marked unverified and change-later.
SCHEDULE_A_2026_REFUSAL=provisional_2026.warning("f1040sa")

def refuse_unpinned_year(*records):
    """2026 uses 2025 Schedule A rules as a provisional placeholder; nothing is refused here now."""
    return None

def need(ok,message):
    if not ok: raise guided("Schedule A (Form 1040)", "Reviewed input",
                   message,
                   "Correct the Schedule A inventory item this message names, then recompute.")

def money_map(v):
    return {k:usd(n) for k,n in v.items()}

def receipt(r,fields,schema,year,pin,review_key,accept_year=None):
    shape(r,fields)
    want=year if accept_year is None else accept_year
    need(r["schema"]==schema and type(r["tax_year"]) is int and r["tax_year"]==want,
         "Unsupported year or reviewed source schema.")
    need(type(pin) is str and digest(r)==pin,"Reviewed source digest mismatch.")
    for k in ("client_id","revision_id"):ident(r[k])
    need(type(r["filing_status"]) is str and r["filing_status"] in STATUSES,"Unsupported filing status.")
    reviewed(r[review_key])

def salt_limit(status,magi,year=2025):
    # IRS Schedule A SALT worksheet computes reduction from the full cap and
    # applies the one-half factor for MFS at the end, not at the start.
    separate=status=="mfs"
    # IRC 164(b)(7)(A)-(B), amounts in cents.
    need(year in (2025,2026),"SALT phaseout requires 2025 or 2026.")
    cap,threshold=(4_040_000,50_500_000) if year==2026 else (4_000_000,50_000_000)
    if separate: threshold//=2
    excess=max(0,magi-threshold)
    reduction=rate(excess,30,100)
    before_split=max(1_000_000,cap-reduction)
    limit=rate(before_split,1,2) if separate else before_split
    return limit,{"threshold":usd(threshold),"excess_magi":usd(excess),
        "phaseout_before_mfs_split":usd(reduction),"limit_before_mfs_split":usd(before_split),
        "effective_limit":usd(limit)}

def _limited_pair(a,b,n):
    total=rate(a+b,n,1000)
    first=rate(a,n,1000)
    return first,total-first

def mortgage_calculation(loans,status):
    balances=dict.fromkeys(MORTGAGE,0)
    payments=dict.fromkeys(MONEY_FIELDS,0)
    ids=set();docs=set();refs=[]
    for r in rows(loans,100):
        shape(r,LOAN);reviewed(r["reviewed"])
        loan=ident(r["loan_id"]);doc=ident(r["source_document_id"])
        need(loan not in ids and doc not in docs,"Duplicate reviewed loan or source.")
        ids.add(loan);docs.add(doc)
        cat=r["debt_category"]
        need(type(cat) is str and cat in balances,"Mixed-use or unclassified mortgage debt is unsupported.")
        bal=cents(r["average_balance"])
        p={k:cents(r[k]) for k in MONEY_FIELDS}
        need(bal>0,"Reviewed positive annual average balance required.")
        balances[cat]+=bal
        for k,v in p.items():payments[k]+=v
        refs.append({"loan_id":loan,"source_document_id":doc,"debt_category":cat,"average_balance":usd(bal)})
    grand,old,new=(balances[k] for k in MORTGAGE)
    old_cap=50_000_000 if status=="mfs" else 100_000_000
    new_cap=37_500_000 if status=="mfs" else 75_000_000
    line4=max(grand,old_cap);line5=grand+old;line6=min(line4,line5)
    line9=max(line6,new_cap);line10=line6+new
    limit=line6 if not new or line6>=new_cap else min(line9,line10)
    total=grand+old+new
    # Pub 936 Table 1 line 14: ratio rounded to three decimal places.
    ratio=1000 if total<=limit else rate(limit,1000,total)
    ir,io=_limited_pair(payments["interest_1098"],payments["interest_other"],ratio)
    pr,po=_limited_pair(payments["points_1098"],payments["points_other"],ratio)
    allowed={"8a":ir+pr,"8b":io,"8c":po,"8e":ir+io+pr+po}
    work={"average_balances":money_map(balances),"payments_before_limit":money_map(payments),
        "table1_lines":money_map({"1":grand,"2":old,"3":old_cap,"4":line4,"5":line5,"6":line6,
            "7":new,"8":new_cap,"9":line9,"10":line10,"11":limit,"12":total,
            "13":payments["interest_1098"]+payments["interest_other"],"15":ir+io,
            "16":payments["interest_1098"]+payments["interest_other"]-ir-io}),
        "ratio":f"{ratio//1000}.{ratio%1000:03d}","deductible_points":usd(pr+po),
        "nondeductible_interest_points":usd(sum(payments.values())-allowed["8e"]),
        "reviewed_loan_sources":sorted(refs,key=lambda r:r["loan_id"]),
        "table1_limitation_applies":total>limit}
    return allowed,payments,total,work

def charity_calculation(current,prior,agi,itemize,year=2025):
    cap=max(0,agi)*60//100
    current_used=min(current,cap)
    room=cap-current_used
    valid=[];ids=set();docs=set()
    for row in rows(prior,1000):
        shape(row,VINTAGE);reviewed(row["reviewed"])
        cid=ident(row["carry_id"]);doc=ident(row["source_document_id"])
        origin=row["origin_year"];amount=cents(row["amount"])
        need(type(origin) is int and year-5<=origin<=year-1 and amount>0,
            "Expired, future, or empty charitable carryover.")
        need(cid not in ids and doc not in docs,"Duplicate charitable carryover or source.")
        ids.add(cid);docs.add(doc);valid.append((origin,cid,doc,amount))
    carry_used=0;expired=0;future=[];detail=[]
    for origin,cid,doc,amount in sorted(valid):
        used=min(room,amount);room-=used;carry_used+=used
        left=amount-used;exp=left if origin==year-5 else 0;expired+=exp
        detail.append({"carry_id":cid,"origin_year":origin,"source_document_id":doc,
            "opening":usd(amount),"used_if_itemized":usd(used),"expired_if_itemized":usd(exp),
            "remaining_if_itemized":usd(left-exp)})
        if left-exp:
            future.append({"carry_id":cid,"origin_year":origin,"amount":usd(left-exp),"source_document_id":doc,"reviewed":False})
    new=current-current_used
    if new:
        future.append({"origin_year":year,"amount":usd(new),"source_document_id":None,"reviewed":False})
    return current_used,carry_used,sum(v[3] for v in valid),{"cash60_limit":usd(cap),
        "current_allowed":usd(current_used),"current_excess":usd(new),"prior_allowed":usd(carry_used),
        f"expired_after_{year}_if_itemized":usd(expired),"detail":detail,
        "next_year_if_itemized_unreviewed":future,
        "carryout_admission":"requires_review" if itemize else "unsupported_standard_deduction_continuity",
        "continuity_requires_separate_review":True}

def calculate(current,prior,trusted,*,casualty_loss=None):
    """Reviewed domestic 2024 or 2025 Schedule A, ordinary cash 60% gifts only.
    The year is current["tax_year"]; the charity opening is the year before.

    `magi` is SALT worksheet line 4: AGI (line 2) plus line 3e, the excluded Puerto Rico
    income and Form 2555 lines 45 and 50 and Form 4563 line 15 amounts, so it is never
    below AGI (i1040sca--2025.pdf sha256 b0999b12..., Line 5e worksheet).
    Scope excludes negative AGI, NOL
    effects, noncash or other-limit donations, standard-deduction-year
    continuity, changed filing status/spouse, casualty/disaster adjustments,
    other taxes or line 16 deductions other than the reviewed Form 4684 Section B
    income-producing casualty loss passed as `casualty_loss` (the result of
    taxora.form4684_section_b.part2), mixed-use/refinance exceptions, unreviewed
    mortgage points, mortgage credit and seller-financed loans.
    Investment-interest amount must already be reviewed after Form 4952 or
    its filing exception; no separate calculation or source admission here.
    Expense amounts are eligible gross amounts before recorded offsets.
    Alternative actual/table sales-tax totals are reviewed options; table
    value includes its reviewed specified purchases. Never add alternatives.
    """
    shape(trusted,("current","prior"))
    declared=current.get("tax_year") if type(current) is dict else None
    provisional=declared==2026
    year=2024 if declared==2024 else 2025
    receipt(current,CURRENT,"taxora/reviewed-schedule-a/1",year,trusted["current"],"scope_reviewed",
            accept_year=2026 if provisional else None)
    receipt(prior,PRIOR,"taxora/reviewed-charity-opening/1",year-1,trusted["prior"],"reviewed",
            accept_year=2025 if provisional else None)
    need(current["client_id"]==prior["client_id"] and current["filing_status"]==prior["filing_status"]
        and ident(current["prior_revision_id"])==prior["revision_id"],"Charity opening identity or revision mismatch.")
    casualty=0
    if casualty_loss is not None:
        expected_casualty=2026 if provisional else year
        need(type(casualty_loss) is dict and casualty_loss.get("tax_year",2025)==expected_casualty,
             f"Casualty loss input must be a {expected_casualty} Form 4684 Section B result.")
        need(type(casualty_loss) is dict and "to_schedule_a_line_16" in casualty_loss,
             "Casualty loss input must be the Form 4684 Section B Part II result.")
        raw=casualty_loss["to_schedule_a_line_16"]
        need(not isinstance(raw,bool) and isinstance(raw,(Decimal,int,str)),
             "Form 4684 Section B line 16 must be an exact dollar amount.")
        try:
            d=raw if isinstance(raw,Decimal) else Decimal(str(raw))
        except Exception:
            raise guided("Form 4684", "Section B line 16",
                "Form 4684 Section B line 16 must be an exact dollar amount.",
                "Enter the line 16 amount as an exact decimal dollar value.") from None
        need(d.is_finite() and d>=0 and d==d.quantize(Decimal("0.01")),
             "Form 4684 Section B line 16 must be a non-negative amount with at most two decimals.")
        casualty=int(d*100)
    status=current["filing_status"];agi=cents(current["agi"]);magi=cents(current["magi"])
    need(magi>=agi,"SALT worksheet line 4 (AGI plus line 3e exclusions) cannot be below AGI.")
    itemize=current["itemize"];need(type(itemize) is bool,"Explicit itemization decision required.")
    election=current["tax_election"]
    need(type(election) is str and election in ("state_income","sales_actual","sales_table"),
         "Explicit income or sales tax election required.")
    amounts=dict.fromkeys(CATEGORIES,0);ids=set();pairs=set();trace=[]
    for row in rows(current["expenses"],5000):
        shape(row,EXPENSE);reviewed(row["reviewed"])
        iid=ident(row["item_id"]);doc=ident(row["source_document_id"]);cat=row["category"]
        need(type(cat) is str and cat in amounts,"Unknown or unsupported expense category.")
        need(iid not in ids and (doc,cat) not in pairs,"Duplicate expense allocation or source/category.")
        ids.add(iid);pairs.add((doc,cat))
        paid=cents(row["eligible_paid"]);reimb=cents(row["reimbursement"]);elsewhere=cents(row["deducted_elsewhere"])
        need(reimb+elsewhere<=paid,"Reimbursements and other deductions exceed eligible expense.")
        if cat in ("sales_table","investment_interest_allowed"):
            need(not reimb and not elsewhere,"Already reviewed net worksheet amounts cannot be adjusted twice.")
        if cat=="state_income":
            # Prior-year state refunds are not reductions of this year's tax
            # deduction; expected current-year refunds are not subtractions.
            need(not reimb,"State income tax refund/credit needs separate year-specific review.")
        amounts[cat]+=paid-reimb-elsewhere
        trace.append({"item_id":iid,"source_document_id":doc,"category":cat,"net":usd(paid-reimb-elsewhere)})
    need(sum(1 for x in trace if x["category"]=="sales_table")<=1,"Use one reviewed complete optional sales-tax worksheet.")
    need(sum(1 for x in trace if x["category"]=="investment_interest_allowed")<=1,
         "Use one reviewed total allowed investment-interest amount.")
    mortgage,payments,average,mortgage_trace=mortgage_calculation(current["mortgages"],status)
    c11,c13,carryin,charity=charity_calculation(amounts["cash_charity60"],prior["cash60_vintages"],agi,itemize,declared)
    ctrl=current["controls"];shape(ctrl,("source_document_id","totals","reviewed"));reviewed(ctrl["reviewed"])
    control_id=ident(ctrl["source_document_id"])
    need(control_id not in {d for d,c in pairs} and control_id not in {r["source_document_id"] for r in current["mortgages"]}
         and control_id not in {r["source_document_id"] for r in prior["cash60_vintages"]},
         "Independent control cannot reuse a source document.")
    totals={**amounts,**payments,"average_debt":average,"prior_charity":carryin}
    shape(ctrl["totals"],CONTROL_FIELDS)
    need(all(cents(ctrl["totals"][k])==v for k,v in totals.items()),"Reviewed Schedule A control totals do not reconcile.")
    # 2025 Schedule A SALT worksheet: line 2 is Form 1040 line 11b (AGI), line 3e the
    # Puerto Rico / Form 2555 / Form 4563 exclusions, line 4 their sum (the reviewed magi).
    if year==2024:
        limit=500_000 if status=="mfs" else 1_000_000
        salt={"effective_limit":usd(limit)}
    else:
        limit,salt=salt_limit(status,magi,declared)
        salt={"line2_agi":usd(agi),"line3e_exclusions":usd(magi-agi),"line4":usd(magi),**salt}
    floor=rate(agi,75,1000)
    l={"1":amounts["medical"],"2":agi,"3":floor,"4":max(0,amounts["medical"]-floor),
        "5a":amounts[election],"5b":amounts["real_estate"],"5c":amounts["personal_property"]}
    l["5d"]=l["5a"]+l["5b"]+l["5c"];l["5e"]=min(limit,l["5d"]);l["6"]=0;l["7"]=l["5e"]
    l.update(mortgage);l["9"]=amounts["investment_interest_allowed"];l["10"]=l["8e"]+l["9"]
    l.update({"11":c11,"12":0,"13":c13,"14":c11+c13,"15":0,"16":casualty})
    l["17"]=sum(l[k] for k in ("4","7","10","14","15","16"))
    if provisional:
        # Ordinary 60% cash gifts only. Carry-in is on draft line 14.
        gross = c11 + c13
        floor_amount = rate(max(0,agi),5,1000)
        denied = min(gross, floor_amount)
        l.pop("13")
        l["14"] = c13
        l["15"] = gross - denied
        l["16"] = 0
        l["17d"] = l["17z"] = casualty
        l["17"] = sum(l[k] for k in ("4","7","10","15","16","17z"))
        charity.update(floor=usd(floor_amount), floor_disallowed=usd(denied),
                       deductible_after_floor=usd(l["15"]))
        # 170(d)(1)(C) adds the disallowed portion to the excess only
        # if this contribution year already has excess to carry forward.
        if cents(charity["current_excess"]) > 0:
            new = charity["next_year_if_itemized_unreviewed"][-1]
            new["amount"] = usd(cents(new["amount"]) + denied)
            charity["floor_added_to_current_excess"] = usd(denied)
        else:
            charity["floor_added_to_current_excess"] = "0.00"
    out={"schema":"taxora/schedule-a-workpaper/1","version":VERSION if year==2025 else VERSION_2024,"tax_year":year,
        "client_id":current["client_id"],"revision_id":current["revision_id"],"filing_status":status,
        "agi":usd(agi),"magi":usd(magi),"input_digests":dict(trusted),"sources":dict(SOURCES if year==2025 else SOURCES_2024),
        "line_candidates":money_map(l),"sales_tax_election":election!="state_income",
        "tax_election":election,"alternative_tax_totals":{k:usd(amounts[k]) for k in CATEGORIES[1:4]},
        "salt":salt,"mortgage":mortgage_trace,"charity":charity,"itemize":itemize,
        "casualty_loss_line16":usd(casualty),
        "expense_trace":sorted(trace,key=lambda x:x["item_id"]),"control_source_document_id":control_id,
        "return_line_candidate_if_itemized":usd(l["17"]),
        "diagnostics":[{"code":"SCHEDULE_A.PARTIAL","severity":"error","message":"Reviewed Schedule A arithmetic only; classification and filing require review."}],
        "can_finalize":False,"can_file":False,"can_efile":False}
    if provisional:
        out=provisional_2026.mark(out,"f1040sa")
        out["tax_year"]=2026
        # "17" is the legacy subtotal key. The 1040 composer resolves
        # the final draft line 18 after both Schedule 1-A and QBI.
        from taxora.deductions_2026 import itemized_limit
        limit_work = itemized_limit(status, agi, l["17"], 0, 0)
        out["before_section_68"] = usd(l["17"])
        out["needs_return_limit"] = bool(cents(limit_work["base"]))
        if out["needs_return_limit"]:
            out["return_line_candidate_if_itemized"] = None
        else:
            out["line_candidates"]["18"] = usd(l["17"])
        out["salt"]["limit_tax_year"]=2026
        out["sources"]["salt_limit"]="26 USC 164(b)(7)"
        out["rules_tax_year"]=2025
        out["version"]=VERSION+"-provisional-2026"
        out["diagnostics"]=out["diagnostics"]+[{"code":"PROVISIONAL_2026","severity":"review",
            "message":provisional_2026.warning("f1040sa")}]
    return out

def calculate_with_deductions(current,prior,deduction_request,trusted,*,casualty_loss=None):
    """Bind Schedule A to the existing standard/Schedule 1-A workpaper.
    An independently reviewed deduction election is required; never
    automatically choose the larger number (state effects may differ).
    """
    refuse_unpinned_year(current,prior,deduction_request)
    shape(trusted,("current","prior","deductions"))
    a=calculate(current,prior,{k:trusted[k] for k in ("current","prior")},casualty_loss=casualty_loss)
    d=deductions(deduction_request,trusted["deductions"])
    need(all(current[k]==deduction_request[k] for k in ("client_id","revision_id","filing_status","tax_year")),
         "Deduction workpaper identity mismatch.")
    need(cents(current["agi"])==cents(deduction_request["agi"],True) and
         cents(current["magi"])==cents(deduction_request["magi"],True),"Deduction income mismatch.")
    std=deduction_request["standard"]
    selected=std["method"]=="itemized"
    need(selected==current["itemize"],"Reviewed deduction election mismatch.")
    need(cents(std["itemized_allowed"])==cents(a["line_candidates"]["17"]),
         "Entered itemized amount differs from computed Schedule A.")
    need(not std["mfs_spouse_itemizes"] or selected,"Separate filer whose spouse itemizes cannot elect standard deduction.")
    a["line18_election_candidate"]=selected and cents(a["line_candidates"]["17"])<cents(d["standard"]["standard_allowed"])
    result={"schema":"taxora/itemized-and-standard-workpaper/1","tax_year":a["tax_year"],
        "client_id":a["client_id"],"revision_id":a["revision_id"],"input_digests":dict(trusted),
        "schedule_a":a,"deductions":d,"return_line_candidates":d["return_line_candidates"],
        "income_before_qbi_unfloored":d["income_before_qbi_unfloored"],
        "can_finalize":False,"can_file":False,"can_efile":False}
    if a.get("provisional_2026"):
        if selected and a.get("needs_return_limit"):
            need(False, "Use the 2026 Form 1040 composer to reconcile section 68 with QBI and Schedule 1-A.")
        return provisional_2026.mark(result,"f1040sa")
    return result
