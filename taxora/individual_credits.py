"""Schedule 8812 review-only CTC, ODC and ACTC for tax years 2024 and 2025.

2024 Schedule 8812 (f1040s8--2024.pdf, sha256 8b5143ca127b754b2e65904f6be14712b5be612056989bdf06e096ecc500f977)
uses the same line structure and phase-out as 2025 but line 5 multiplies qualifying children by
$2,000 (not $2,200). Line 7 is $500 per other dependent, the additional child tax credit is
$1,700 per child, and the $200,000 / $400,000 thresholds and $2,500 earned-income floor are
unchanged.

Domestic ordinary resident individual cases only. Explicit reviewed
dependency, citizenship, TIN timing, claim and no prior disallowance.
Credit Limit A admitted only where B is unnecessary and other credits
are priority amounts under worksheet A. No raw identity numbers stored.
"""
from .individual_payroll import WorkpaperError,cents,usd,digest,ident,reviewed,shape,rows,rate, guided

VERSION="2025.US.8812.reviewed.1"
CTC_PER_CHILD={2024:200000,2025:220000,2026:220000}  # $2,000 for 2024, $2,200 for 2025 and 2026
SOURCES={"form":"https://www.irs.gov/pub/irs-prior/f1040s8--2025.pdf",
 "instructions":"https://www.irs.gov/instructions/i1040s8",
 "2024":"https://www.irs.gov/pub/irs-prior/f1040s8--2024.pdf",
 "2026":"https://www.irs.gov/pub/irs-pdf/f1040s8.pdf",
 "2026_rev_proc":"https://www.irs.gov/pub/irs-drop/rp-25-32.pdf"}
STATUS=("single","mfj","mfs","hoh","qss")
ROOT=("schema","tax_year","client_id","revision_id","source_document_id","filing_status",
 "scope_reviewed","ordinary_earned_income_reviewed","no_worksheet_b_or_disallowance_reviewed",
 "agi","magi","filers","dependents","line18_tax","priority_credits","earned_income",
 "social_medicare_withheld","half_se_tax","eitc","excess_ss_credit","controls")
FILER=("owner_id","role","tin_status","reviewed")
DEPENDENT=("dependent_id","source_document_id","claim","age_at_year_end","domestic_eligible",
 "qualifying_child_reviewed","tin_status","reviewed")
CONTROL=("source_document_id","ctc_count","odc_count","19","28","reviewed")
FILER_TINS=("valid_ssn","other_ssn","itin")
CHILD_TINS=(*FILER_TINS,"atin","none_or_late")

def need(ok,msg):
    if not ok:raise guided("Schedule 8812 (Form 1040)", "Reviewed input",
                  msg,
                  "Correct the Schedule 8812 request item this message names, then recompute from the corrected source.")
def count(n):
    need(type(n) is int and 0<=n<=100,"Invalid reviewed dependent count.");return n
def boolean(b):
    need(type(b) is bool,"Explicit reviewed boolean required.");return b
def money(x):return {str(k):usd(v) for k,v in x.items()}

def calculate(q,pin):
    shape(q,ROOT)
    need(q["schema"]=="taxora/reviewed-child-credits/1" and type(q["tax_year"]) is int and q["tax_year"] in CTC_PER_CHILD,
         "Unsupported dependent-credit year or schema.")
    year=q["tax_year"]
    need(type(pin) is str and digest(q)==pin,"Reviewed child-credit source digest mismatch.")
    for k in ("client_id","revision_id","source_document_id"):ident(q[k])
    for k in ("scope_reviewed","ordinary_earned_income_reviewed","no_worksheet_b_or_disallowance_reviewed"):reviewed(q[k])
    status=q["filing_status"];need(type(status) is str and status in STATUS,"Unsupported filing status.")
    agi=cents(q["agi"],True);magi=cents(q["magi"],True);need(agi==magi,"Foreign/territorial MAGI adjustments need separate review.")
    filers={};roles=set()
    for r in rows(q["filers"],2):
        shape(r,FILER);reviewed(r["reviewed"]);owner=ident(r["owner_id"])
        role=r["role"];tin=r["tin_status"]
        need(type(role) is str and role in ("taxpayer","spouse") and role not in roles and owner not in filers,
             "Duplicate or invalid return person.")
        need(type(tin) is str and tin in FILER_TINS,"Filer TIN must be reviewed timely SSN/ITIN.")
        filers[owner]=tin;roles.add(role)
    need(roles==({"taxpayer","spouse"} if status=="mfj" else {"taxpayer"}),"Return roster and filing status disagree.")
    ctc_filer=any(tin=="valid_ssn" for tin in filers.values())
    seen=set(filers);docs={q["source_document_id"]};ctc=odc=0;trace=[]
    for r in rows(q["dependents"],100):
        shape(r,DEPENDENT);reviewed(r["reviewed"])
        did=ident(r["dependent_id"]);doc=ident(r["source_document_id"])
        need(did not in seen and doc not in docs,"Duplicate or filer dependent identity or source.")
        seen.add(did);docs.add(doc)
        age=r["age_at_year_end"];need(type(age) is int and 0<=age<=120,"Invalid reviewed dependent age.")
        domestic=boolean(r["domestic_eligible"]);child=boolean(r["qualifying_child_reviewed"])
        tin=r["tin_status"];need(type(tin) is str and tin in CHILD_TINS,"Unsupported dependent TIN classification.")
        claim=r["claim"];need(type(claim) is str and claim in ("ctc","odc","none"),"Explicit reviewed dependent-credit classification required.")
        ctc_possible=ctc_filer and domestic and child and age<17 and tin=="valid_ssn"
        odc_possible=domestic and tin!="none_or_late" and not ctc_possible
        if claim=="ctc":
            need(ctc_possible,"CTC SSN, age or dependency facts do not qualify.");ctc+=1
        elif claim=="odc":
            need(odc_possible,"ODC TIN, residency or CTC overlap requires review.");odc+=1
        trace.append({"dependent_id":did,"source_document_id":doc,"claim":claim})
    tax=cents(q["line18_tax"]);prior=cents(q["priority_credits"])
    need(prior<=tax,"Priority credit amount exceeds reviewed tax liability.")
    earned=cents(q["earned_income"]);withheld=cents(q["social_medicare_withheld"])
    half=cents(q["half_se_tax"]);eitc=cents(q["eitc"]);excess=cents(q["excess_ss_credit"])
    l={"1":agi,"2a":0,"2b":0,"2c":0,"2d":0,"3":magi,"5":ctc*CTC_PER_CHILD[year],"7":odc*50000,
       "9":40000000 if status=="mfj" else 20000000}
    l["8"]=l["5"]+l["7"];l["10"]=((max(0,magi-l["9"])+99999)//100000)*100000
    l["11"]=l["10"]//20;l["12"]=max(0,l["8"]-l["11"]);l["13"]=tax-prior
    l["14"]=min(l["12"],l["13"])
    l["16a"]=l["12"]-l["14"];l["16b"]=ctc*170000;l["17"]=min(l["16a"],l["16b"])
    l["18a"]=earned;l["18b"]=0;l["19"]=max(0,earned-250000);l["20"]=rate(l["19"],15,100)
    part_b=ctc>=3 and l["17"]>l["20"]
    if part_b:
        l["21"]=withheld;l["22"]=half;l["23"]=withheld+half;l["24"]=eitc+excess
        l["25"]=max(0,l["23"]-l["24"]);l["26"]=max(l["20"],l["25"])
    l["27"]=min(l["17"],l["26"] if part_b else l["20"])
    ctrl=q["controls"];shape(ctrl,CONTROL);reviewed(ctrl["reviewed"])
    need(ident(ctrl["source_document_id"]) not in docs,"Circular child-credit controls.")
    need(count(ctrl["ctc_count"])==ctc and count(ctrl["odc_count"])==odc and
        cents(ctrl["19"])==l["14"] and cents(ctrl["28"])==l["27"],"Independent child-credit controls do not reconcile.")
    out=money(l);out["4"]=ctc;out["6"]=odc
    skip=[]
    if not l["12"]:skip.extend(("13","14"))
    if not l["16a"] or not l["16b"]:skip.extend(("16b","17","18a","18b","19","20"))
    elif not l["19"]:skip.append("19")
    if not part_b:skip.extend(map(str,range(21,27)))
    return {"schema":"taxora/child-credits-workpaper/1","tax_year":year,"version":VERSION,"client_id":q["client_id"],
        "revision_id":q["revision_id"],"filing_status":status,"input_digest":pin,"sources":dict(SOURCES),
        "line_candidates":out,"skip_line_candidates":sorted(set(skip)),"part_ii_b_used":part_b,
        "credit_limit_worksheet_a":money({"1":tax,"2":prior,"3":tax-prior,"4":0,"5":tax-prior}),
        "dependent_trace":trace,"return_line_candidates":{"1040.19":usd(l["14"]),"1040.28":usd(l["27"])},
        "diagnostics":[{"code":"CHILD_CREDITS.PARTIAL","severity":"error","message":"Reviewed ordinary Schedule 8812 calculation only; eligibility and filing require separate review."}],
        "can_finalize":False,"can_file":False,"can_efile":False}

def bind_settlement(q,pin,envelope,expected_digest):
    """Recompute existing income-tax-settlement chain; reject credit, tax,
    withholding or earned-income mismatches. Only ordinary employment
    income and self-employment profit, no combat pay, statutory employee,
    special payroll tax or community property allocations. Independently
    reviewed EIC and priority-credit totals remain upstream inputs.
    """
    from .individual_workpapers import run
    from .individual_payroll import calculate as payroll
    need(type(envelope) is dict and envelope.get("workpaper")=="income-tax-settlement"
         and digest(envelope)==expected_digest,"Reviewed tax settlement chain required.")
    out=run(envelope);c=calculate(q,pin)
    need(all(out[k]==q[k] for k in ("tax_year","client_id","revision_id")),"Child-credit return identity mismatch.")
    inc=out["income_chain"]["income"];l=out["1040_line_candidates"]
    need(inc["filing_status"]==q["filing_status"] and cents(inc["1040_line_candidates"]["11a"],True)==cents(q["agi"],True),
         "Child-credit filing status or AGI mismatch.")
    need(cents(l["18"])==cents(q["line18_tax"]) and cents(l["20"])==cents(q["priority_credits"])
         and cents(l["19"])==cents(c["return_line_candidates"]["1040.19"]) and cents(l["28"])==cents(c["return_line_candidates"]["1040.28"])
         and cents(l["27a"])==cents(q["eitc"]),"Settlement credits or worksheet A inputs differ.")
    request=envelope["records"]["income_chain"];p=request["records"]["payroll"]
    pr=payroll(p,request["trusted"]["payroll"]);pl=pr["return_line_candidates"]
    half=cents(pl["schedule1.15"]);excess=cents(pl["schedule3.11"])
    wages=cents(inc["1040_line_candidates"]["1z"])
    business=sum(cents(a["net_se_income"],True) for a in p["activities"])
    earned=max(0,wages+business-half)
    withheld=sum(cents(w["box4"])+cents(w["box6"]) for w in p["w2s"])
    need(earned==cents(q["earned_income"]) and half==cents(q["half_se_tax"]) and excess==cents(q["excess_ss_credit"])
         and withheld==cents(q["social_medicare_withheld"]),"Earned-income or payroll credit inputs differ.")
    need({r["owner_id"]:r["role"] for r in q["filers"]}=={r["owner_id"]:r["role"] for r in p["people"]},"Child-credit filer roster mismatch.")
    if c["part_ii_b_used"]:
        need(not cents(pl["schedule2.11"]) and not cents(pl["1040.25c.additional_medicare_component"]),
             "Part II-B with Additional Medicare Tax requires special worksheet review.")
    return {"schema":"taxora/child-credits-and-settlement-workpaper/1","tax_year":q["tax_year"],
        "client_id":q["client_id"],"revision_id":q["revision_id"],"input_digests":{"credits":pin,"tax_settlement":expected_digest},
        "credits":c,"tax_settlement":out,"1040_line_candidates":dict(l),"can_finalize":False,"can_file":False,"can_efile":False}
