"""2025 Schedule 8812 review-only CTC, ODC, ACTC and Worksheet B.

Domestic ordinary resident individual cases only. Explicit reviewed
dependency, citizenship, TIN timing, claim and no prior disallowance.
Worksheet B calculates the specified adoption, home-energy, mortgage and
DC homebuyer credit interaction. Additional Medicare tax is included in
Worksheet B and ACTC limits; RRTA remains outside this package.
No raw identity numbers stored.
"""
from .individual_payroll import WorkpaperError,cents,usd,digest,ident,reviewed,shape,rows,rate
from .diagnostics import DiagnosticError, make
from .source_registry import get_source

VERSION="2025.US.8812.reviewed.5"
SOURCE_RECORDS={"form":get_source("f1040s8",2025),"instructions":get_source("i1040s8",2025),
                "form8959":get_source("f8959",2025),"instructions8959":get_source("i8959",2025)}
SOURCES={key:source.url for key,source in SOURCE_RECORDS.items()}
SOURCE_HASHES={key:source.sha256 for key,source in SOURCE_RECORDS.items()}
STATUS=("single","mfj","mfs","hoh","qss")
ROOT=("schema","tax_year","client_id","revision_id","source_document_id","filing_status",
 "scope_reviewed","ordinary_earned_income_reviewed","no_prior_disallowance_reviewed",
 "agi","magi","filers","dependents","line18_tax","schedule3_line8","credit_limit_schedule3","earned_income",
 "social_medicare_withheld","half_se_tax","eitc","excess_ss_credit","worksheet_b","controls")
FILER=("owner_id","role","tin_status","reviewed")
DEPENDENT=("dependent_id","source_document_id","claim","age_at_year_end","domestic_eligible",
 "qualifying_child_reviewed","tin_status","reviewed")
CONTROL=("source_document_id","ctc_count","odc_count","19","28","reviewed")
FILER_TINS=("valid_ssn","other_ssn","itin")
CHILD_TINS=(*FILER_TINS,"atin","none_or_late")
CREDIT_LIMIT_KEYS=("1","2","3","4","5b","6d","6f","6l","6m")
WORKSHEET_B=("reviewed","claims","form2555_filed","schedule2_lines","schedule3_lines","line27a",
             "form8959_lines","rrta_not_applicable_reviewed")
WORKSHEET_B_CLAIMS=("mortgage_interest","adoption","residential_clean_energy","dc_homebuyer")
WORKSHEET_B_S2=("5","6","13")
WORKSHEET_B_S3=("5a","6c","6g","6h","11")
FORM8959_LINES=("7","13","22")

def need(ok,msg):
    if not ok:
        raise CreditDiagnosticError(make("blocker", "Form 8812", "credit workpaper", msg,
                                         "Correct the reviewed child-credit input and recompute."))

class CreditDiagnosticError(WorkpaperError, DiagnosticError):
    """Backward-compatible credit refusal carrying a structured diagnostic."""
    def __init__(self, diagnostic):
        WorkpaperError.__init__(self, diagnostic.text())
        self.diagnostic = diagnostic

def diagnostic_need(ok, line, message, fix):
    if not ok:
        raise CreditDiagnosticError(make("blocker", "Form 8812", line, message, fix))
def count(n):
    need(type(n) is int and 0<=n<=100,"Invalid reviewed dependent count.");return n
def boolean(b):
    need(type(b) is bool,"Explicit reviewed boolean required.");return b
def money(x):return {str(k):usd(v) for k,v in x.items()}

def calculate(q,pin):
    shape(q,ROOT)
    need(q["schema"]=="taxora/reviewed-child-credits/3" and type(q["tax_year"]) is int and q["tax_year"]==2025,
         "Unsupported dependent-credit year or schema.")
    need(type(pin) is str and digest(q)==pin,"Reviewed child-credit source digest mismatch.")
    for k in ("client_id","revision_id","source_document_id"):ident(q[k])
    for k in ("scope_reviewed","ordinary_earned_income_reviewed","no_prior_disallowance_reviewed"):reviewed(q[k])
    status=q["filing_status"];need(type(status) is str and status in STATUS,"Unsupported filing status.")
    agi=cents(q["agi"],True);magi=cents(q["magi"],True)
    diagnostic_need(agi==magi, "3", "AGI and MAGI do not agree for the reviewed child-credit worksheet.",
                    "Reconcile Form 8812 line 3 to the reviewed Form 1040 AGI before calculating credits.")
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
    tax=cents(q["line18_tax"]);schedule3_line8=cents(q["schedule3_line8"])
    diagnostic_need(schedule3_line8<=tax, "20", "Schedule 3 line 8 exceeds reviewed Form 1040 line 18 tax.",
                    "Reconcile Schedule 3 line 8 with Schedule 3 and Form 1040 line 18.")
    worksheet_lines=q["credit_limit_schedule3"]
    shape(worksheet_lines,CREDIT_LIMIT_KEYS)
    worksheet_priority={k:cents(worksheet_lines[k]) for k in CREDIT_LIMIT_KEYS}
    prior=sum(worksheet_priority.values())
    diagnostic_need(prior<=tax, "13", "Credit Limit Worksheet A priority credits exceed line 1 tax.",
                    "Reconcile the listed Schedule 3 lines to Worksheet A line 1 tax.")
    earned=cents(q["earned_income"]);withheld=cents(q["social_medicare_withheld"])
    half=cents(q["half_se_tax"]);eitc=cents(q["eitc"]);excess=cents(q["excess_ss_credit"])
    wb=q["worksheet_b"];shape(wb,WORKSHEET_B);reviewed(wb["reviewed"])
    claims=wb["claims"];shape(claims,WORKSHEET_B_CLAIMS)
    for value in claims.values():boolean(value)
    form2555=boolean(wb["form2555_filed"])
    schedule2=wb["schedule2_lines"];shape(schedule2,WORKSHEET_B_S2)
    s2={k:cents(schedule2[k]) for k in WORKSHEET_B_S2}
    schedule3=wb["schedule3_lines"];shape(schedule3,WORKSHEET_B_S3)
    s3={k:cents(schedule3[k]) for k in WORKSHEET_B_S3}
    diagnostic_need(s3["11"]==excess,"Schedule 3 line 11",
        "Worksheet B Schedule 3 line 11 differs from the reviewed excess Social Security credit.",
        "Reconcile Schedule 3 line 11 with the reviewed payroll workpaper.")
    worksheet_b_used=any(claims.values()) and not form2555 and ctc>0
    diagnostic_need(cents(wb["line27a"])==eitc,"Worksheet B line 10",
        "Worksheet B EITC amount differs from Form 1040 line 27a.",
        "Reconcile Worksheet B line 10 with Form 1040 line 27a.")
    rrta_reviewed=boolean(wb["rrta_not_applicable_reviewed"])
    form8959=wb["form8959_lines"];shape(form8959,FORM8959_LINES)
    f8959={k:cents(form8959[k]) for k in FORM8959_LINES}
    diagnostic_need(withheld+f8959["7"]>=f8959["22"],"Worksheet B line 7",
        "Form 8959 withholding exceeds the reviewed Social Security and Medicare tax base.",
        "Reconcile Form 8959 line 22 with W-2 boxes 4 and 6 and Form 8959 line 7.")
    payment_tax=withheld+f8959["7"]-f8959["22"]+rate(f8959["13"],1,2)
    l={"1":agi,"2a":0,"2b":0,"2c":0,"2d":0,"3":magi,"5":ctc*220000,"7":odc*50000,
       "9":40000000 if status=="mfj" else 20000000}
    l["8"]=l["5"]+l["7"];l["10"]=((max(0,magi-l["9"])+99999)//100000)*100000
    l["11"]=l["10"]//20;l["12"]=max(0,l["8"]-l["11"])
    wb_lines=None;worksheet_b_credit=0
    if worksheet_b_used:
        wb_lines={"1":l["12"],"2":ctc*170000,"3":earned}
        wb_lines["4"]=max(0,wb_lines["3"]-250000)
        wb_lines["5"]=rate(wb_lines["4"],15,100)
        if wb_lines["2"]>=510000 and wb_lines["5"]<wb_lines["1"]:
            diagnostic_need(rrta_reviewed,"Worksheet B line 7",
                "RRTA facts are not reviewed for the Additional Medicare/RRTA worksheet.",
                "Review the return for railroad compensation and complete its RRTA tax worksheet if applicable.")
            wb_lines["7"]=payment_tax
            wb_lines["8"]=half+s2["5"]+s2["6"]+s2["13"]
            wb_lines["9"]=wb_lines["7"]+wb_lines["8"]
            wb_lines["10"]=eitc+s3["11"]
            wb_lines["11"]=max(0,wb_lines["9"]-wb_lines["10"])
        else:
            wb_lines["11"]=0
        wb_lines["12"]=max(wb_lines["5"],wb_lines["11"])
        wb_lines["13"]=min(wb_lines["2"],wb_lines["12"])
        wb_lines["14"]=max(0,wb_lines["1"]-wb_lines["13"])
        worksheet_b_credit=sum(s3[k] for k in ("5a","6c","6g","6h"))
    diagnostic_need(not worksheet_b_used or worksheet_b_credit<=wb_lines["14"],"Worksheet B line 15",
        "Claimed Worksheet B credits exceed the available tax on line 14.",
        "Recompute the applicable Schedule 3 credit lines using Worksheet B line 14.")
    if worksheet_b_used:wb_lines["15"]=worksheet_b_credit
    diagnostic_need(not worksheet_b_used or schedule3_line8==prior+worksheet_b_credit,"Schedule 3 line 8",
        "Schedule 3 line 8 does not reconcile to Worksheet A priority credits and Worksheet B line 15.",
        "Reconcile Schedule 3 line 8 with Credit Limit Worksheet A and Worksheet B.")
    worksheet_a_line4=worksheet_b_credit if worksheet_b_used else 0
    worksheet_a_line5=tax-prior-worksheet_a_line4
    diagnostic_need(worksheet_a_line4<=tax-prior,"Worksheet A line 4",
        "Worksheet B credit amount exceeds the tax remaining after Worksheet A line 2.",
        "Reconcile the Worksheet B credits with Credit Limit Worksheet A and Form 1040 line 18.")
    l["13"]=worksheet_a_line5
    l["14"]=min(l["12"],l["13"])
    l["16a"]=l["12"]-l["14"];l["16b"]=ctc*170000;l["17"]=min(l["16a"],l["16b"])
    l["18a"]=earned;l["18b"]=0;l["19"]=max(0,earned-250000);l["20"]=rate(l["19"],15,100)
    part_b=ctc>=3 and l["17"]>l["20"]
    if part_b:
        diagnostic_need(rrta_reviewed,"Schedule 8812 line 21",
            "RRTA facts are not reviewed for the Additional Medicare/RRTA worksheet.",
            "Review railroad compensation and complete the applicable Additional Medicare/RRTA worksheet.")
        l["21"]=payment_tax;l["22"]=half;l["23"]=payment_tax+half;l["24"]=eitc+excess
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
    return {"schema":"taxora/child-credits-workpaper/4","tax_year":2025,"version":VERSION,"client_id":q["client_id"],
        "revision_id":q["revision_id"],"filing_status":status,"input_digest":pin,"sources":dict(SOURCES),
        "source_hashes":dict(SOURCE_HASHES),
        "line_candidates":out,"skip_line_candidates":sorted(set(skip)),"part_ii_b_used":part_b,
        "credit_limit_worksheet_a":{**money({"1":tax,"2":prior,"3":tax-prior,"4":worksheet_a_line4,"5":worksheet_a_line5}),
            "schedule3_lines":money(worksheet_priority)},
        "credit_limit_worksheet_b":money(wb_lines) if worksheet_b_used else None,
        "credit_limit_worksheet_b_threshold_met":(wb_lines["2"]>=510000) if worksheet_b_used else None,
        "credit_limit_worksheet_b_used":worksheet_b_used,
        "dependent_trace":trace,"return_line_candidates":{"1040.19":usd(l["14"]),"1040.28":usd(l["27"])},
        "diagnostics":[{"code":"CHILD_CREDITS.PARTIAL","severity":"error","message":"Reviewed ordinary Schedule 8812 calculation only; eligibility and filing require separate review."}],
        "can_finalize":False,"can_file":False,"can_efile":False}

def review_record(record):
    """Validate and calculate a reviewed Form 8812 record."""
    if not isinstance(record, dict) or set(record) != {"questionnaire", "source_digest"}:
        raise CreditDiagnosticError(make("blocker", "Form 8812", "review record",
            "Reviewed Form 8812 requires questionnaire and source_digest fields.",
            "Provide exactly the reviewed questionnaire and its source digest."))
    q, pin = record["questionnaire"], record["source_digest"]
    if not isinstance(q, dict) or not isinstance(pin, str):
        raise CreditDiagnosticError(make("blocker", "Form 8812", "review record",
            "Form 8812 review record has invalid field types.",
            "Provide a questionnaire object and a text source digest."))
    return calculate(q, pin)

def bind_settlement(q,pin,envelope,expected_digest):
    """Recompute existing income-tax-settlement chain; reject credit, tax,
    withholding or earned-income mismatches. Only ordinary employment
    income and self-employment profit, no combat pay, statutory employee,
    special payroll tax or community property allocations. Independently
    reviewed EIC and Worksheet A Schedule 3 component amounts remain upstream inputs.
    """
    from .individual_workpapers import run
    from .individual_payroll import calculate as payroll
    need(type(envelope) is dict and envelope.get("workpaper")=="income-tax-settlement"
         and digest(envelope)==expected_digest,"Reviewed tax settlement chain required.")
    out=run(envelope)
    request=envelope["records"]["income_chain"];p=request["records"]["payroll"]
    pr=payroll(p,request["trusted"]["payroll"]);pl=pr["return_line_candidates"]
    form8959=pr["form8959"]["line_candidates"]
    need(all(cents(q["worksheet_b"]["form8959_lines"][line])==cents(form8959[line]) for line in FORM8959_LINES),
         "Reviewed Form 8959 inputs differ from the recomputed payroll workpaper.")
    c=calculate(q,pin)
    need(all(out[k]==q[k] for k in ("tax_year","client_id","revision_id")),"Child-credit return identity mismatch.")
    inc=out["income_chain"]["income"];l=out["1040_line_candidates"]
    need(inc["filing_status"]==q["filing_status"] and cents(inc["1040_line_candidates"]["11a"],True)==cents(q["agi"],True),
         "Child-credit filing status or AGI mismatch.")
    need(cents(l["18"])==cents(q["line18_tax"]) and cents(l["20"])==cents(q["schedule3_line8"])
         and cents(l["19"])==cents(c["return_line_candidates"]["1040.19"]) and cents(l["28"])==cents(c["return_line_candidates"]["1040.28"])
         and cents(l["27a"])==cents(q["eitc"]),"Settlement credits or worksheet A inputs differ.")
    half=cents(pl["schedule1.15"]);excess=cents(pl["schedule3.11"])
    wages=cents(inc["1040_line_candidates"]["1z"])
    business=sum(cents(a["net_se_income"],True) for a in p["activities"])
    earned=max(0,wages+business-half)
    withheld=sum(cents(w["box4"])+cents(w["box6"]) for w in p["w2s"])
    need(earned==cents(q["earned_income"]) and half==cents(q["half_se_tax"]) and excess==cents(q["excess_ss_credit"])
         and withheld==cents(q["social_medicare_withheld"]),"Earned-income or payroll credit inputs differ.")
    need({r["owner_id"]:r["role"] for r in q["filers"]}=={r["owner_id"]:r["role"] for r in p["people"]},"Child-credit filer roster mismatch.")
    return {"schema":"taxora/child-credits-and-settlement-workpaper/4","tax_year":2025,
        "client_id":q["client_id"],"revision_id":q["revision_id"],"input_digests":{"credits":pin,"tax_settlement":expected_digest},
        "credits":c,"tax_settlement":out,"1040_line_candidates":dict(l),"can_finalize":False,"can_file":False,"can_efile":False}
