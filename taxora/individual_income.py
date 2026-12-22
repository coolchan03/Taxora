"""2025 ordinary reviewed Form 1040 income and Social Security worksheet.

Recompute retirement and payroll from independent digest-bound receipts.
Income items/adjustments other than the reserved computed components are
reviewed upstream line totals, not inferred from raw tax documents.
"""
from .individual_payroll import calculate as payroll,cents,usd,digest,ident,reviewed,shape,rows,rate,WorkpaperError, guided
from .individual_retirement import calculate as retirement
from .individual_deductions import calculate as deductions

VERSION="2025.US.1040.income.1"
SOURCES={"1040":"https://www.irs.gov/instructions/i1040gi",
 "schedule1":"https://www.irs.gov/pub/irs-prior/f1040s1--2025.pdf",
 "915":"https://www.irs.gov/publications/p915"}
INCOME=("1z","2a","2b","3a","3b","7a","8")
# 15 computed from payroll; 20 reviewed independently with no circular
# IRA/SS dependency; 24z excluded (may entail special modifications).
ADJUST=("11","12","13","14","16","17","18","19a","20","21","23","25")
ROOT=("schema","tax_year","client_id","revision_id","filing_status","mfs_lived_apart_all_year",
 "income_lines","adjustments","benefits","controls","scope_reviewed",
 "no_ira_social_security_interaction_reviewed","no_lump_sum_election_reviewed")
RECORD=("line","source_document_id","amount","reviewed")
SSA=("document_id","owner_id","kind","net_benefits_box5","federal_withholding","reviewed")
CONTROL=("source_document_id","totals","reviewed")
STATUS={"single","mfj","mfs","hoh","qss"}

def need(ok,message):
    if not ok:raise guided("Form 1040", "Income worksheet inputs",
                  message,
                  "Correct the income or adjustment source item this message names, then recompute.")
def money(x):return {str(k):usd(v) for k,v in x.items()}

def social_security(benefits,other,tax_exempt,adjustments,status,mfs_apart):
    need(type(status) is str and status in STATUS and type(mfs_apart) is bool
         and (status=="mfs" or not mfs_apart),"Unsupported Social Security filing status.")
    need(benefits>=0 and tax_exempt>=0 and adjustments>=0,"Invalid Social Security worksheet input.")
    half=rate(benefits,1,2);combined=half+other+tax_exempt
    l={1:benefits,2:half,3:other,4:tax_exempt,5:combined,6:adjustments}
    stop=combined<=adjustments
    together=status=="mfs" and not mfs_apart
    provisional=max(0,combined-adjustments)
    if not stop:
        l[7]=provisional
        if together:
            l[16]=rate(provisional,85,100)
        else:
            l[8]=3200000 if status=="mfj" else 2500000
            if provisional<=l[8]:stop=True
            else:
                l[9]=provisional-l[8];l[10]=1200000 if status=="mfj" else 900000
                l[11]=max(0,l[9]-l[10]);l[12]=min(l[9],l[10]);l[13]=rate(l[12],1,2)
                l[14]=min(half,l[13]);l[15]=rate(l[11],85,100);l[16]=l[14]+l[15]
    if stop:taxable=0
    else:
        l[17]=rate(benefits,85,100);l[18]=min(l[16],l[17]);taxable=l[18]
    return {"line_candidates":money(l),"taxable_benefits":usd(taxable),
        "nontaxable_benefits":usd(benefits-taxable),"provisional_income_unfloored":usd(combined-adjustments),
        "stopped_before_line18":stop,"line6d_apart_candidate":status=="mfs" and mfs_apart}

def calculate(current,retirement_current,retirement_prior,payroll_request,trusted,schedule_se=None,se_owner=None):
    """No negative aggregate SSA benefits, prior-year lump-sum election,
    IRA deduction/SS special worksheet, foreign/adoption/territory exclusions,
    excess-benefit repayment deduction or section 1341 calculation. All
    Schedule 1 and other income inputs independently reviewed; no raw
    qualification inference or tax calculation. MFS community allocations
    excluded. Gross W-2 box 1 not inferred from payroll boxes 3/5.

    Schedule 1 line 15 has exactly one source. Without ``schedule_se`` it is the
    payroll workpaper's self-employment deduction (unchanged). With a reviewed
    Schedule SE result (taxora.schedule_se.schedule_se) for return person
    ``se_owner``, line 15 is that result's line 13 and the payroll workpaper
    takes its SE tax from the same result; self-employment activity rows for
    that person are refused (double entry). A hand-entered line 15 is always
    refused.
    """
    shape(trusted,("income","retirement","retirement_prior","payroll"))
    shape(current,ROOT)
    need(current["schema"]=="taxora/reviewed-income/1" and type(current["tax_year"]) is int and current["tax_year"]==2025,
        "Unsupported income year/schema.")
    need(type(trusted["income"]) is str and digest(current)==trusted["income"],"Reviewed income digest mismatch.")
    for k in ("client_id","revision_id"):ident(current[k])
    for k in ("scope_reviewed","no_ira_social_security_interaction_reviewed","no_lump_sum_election_reviewed"):reviewed(current[k])
    status=current["filing_status"];apart=current["mfs_lived_apart_all_year"]
    need(type(status) is str and status in STATUS and type(apart) is bool and (status=="mfs" or not apart),
         "Unsupported filing status or living-apart fact.")
    for src in (retirement_current,payroll_request):
        need(type(src) is dict and all(src.get(k)==current[k] for k in ("tax_year","client_id","revision_id","filing_status")),
            "Income and upstream return identity mismatch.")
    r=retirement(retirement_current,retirement_prior,{"current":trusted["retirement"],"prior":trusted["retirement_prior"]})
    if schedule_se is not None:
        need(se_owner is not None, "A Schedule SE result needs se_owner, the return person it belongs to.")
        need(all(v["owner_id"]!=se_owner for v in payroll_request["activities"]),
             "Double entry: self-employment activity rows and a Schedule SE result for the same person. "
             "Remove the activity rows; Schedule 1 line 15 comes from the Schedule SE result's line 13.")
        need(type(schedule_se) is dict and type(schedule_se.get("lines")) is dict and "13" in schedule_se["lines"],
             "Schedule SE input must be the result of taxora.schedule_se.schedule_se.")
        p=payroll(payroll_request,trusted["payroll"],{se_owner:schedule_se})
        se_line15=cents(schedule_se["lines"]["13"],True)
        need(se_line15==cents(p["return_line_candidates"]["schedule1.15"],True),
             "Schedule 1 line 15 does not match the Schedule SE line 13 joined into payroll.")
    else:
        p=payroll(payroll_request,trusted["payroll"])
    need(all(d["code"]=="EMPLOYMENT.PARTIAL" for d in p["diagnostics"]),"Unresolved payroll correction.")
    roster={x["owner_id"]:x["role"] for x in payroll_request["people"]}
    need(roster==r["people"],"Retirement and payroll person rosters differ.")
    ret_docs={v["source_document_id"] for v in r["source_trace"]}
    payroll_docs={v["document_id"] for key in ("w2s","activities") for v in payroll_request[key]}
    payroll_docs.update(v["source_document_id"] for v in payroll_request["controls"])
    need(not ret_docs & payroll_docs,"Retirement and payroll source identities overlap.")
    doc_ids=set(ret_docs);trace=[]
    def read_lines(raw,allowed,signed):
        amounts={}
        for row in rows(raw,100):
            shape(row,RECORD);reviewed(row["reviewed"]);key=row["line"];doc=ident(row["source_document_id"])
            need(type(key) is str and key in allowed and key not in amounts and doc not in doc_ids,
                 "Unknown, duplicate or computed-reserved income/adjustment line.")
            doc_ids.add(doc);v=cents(row["amount"],signed and key in ("7a","8"))
            amounts[key]=v;trace.append({"line":key,"source_document_id":doc,"amount":usd(v)})
        need(set(amounts)==set(allowed),"Every reviewed income/adjustment line, including zero, must be explicit.")
        return amounts
    l=read_lines(current["income_lines"],INCOME,True)
    need(all(row.get("line")!="15" for row in rows(current["adjustments"],100)),
         "Schedule 1 line 15 is computed, not entered. Remove the hand-entered line 15; it comes from the "
         "Schedule SE result (line 13) when one is supplied, otherwise from payroll self-employment rows.")
    a=read_lines(current["adjustments"],ADJUST,False)
    need(l["3a"]<=l["3b"],"Qualified dividends must be a subset of ordinary dividends.")
    need(l["7a"]>=(-150000 if status=="mfs" else -300000),"Capital loss exceeds ordinary annual limit; review Schedule D.")
    a["15"]=se_line15 if schedule_se is not None else cents(p["return_line_candidates"]["schedule1.15"])
    # Line 21 (student loan interest) is excluded from the SS worksheet.
    ss_adj=sum(v for k,v in a.items() if k!="21")
    benefits=ss_wh=0
    for row in rows(current["benefits"],100):
        shape(row,SSA);reviewed(row["reviewed"]);doc=ident(row["document_id"]);owner=ident(row["owner_id"])
        need(doc not in doc_ids and doc not in payroll_docs and owner in roster
             and row["kind"] in ("SSA-1099","RRB-1099"),"Duplicate, wrong-owner or unsupported Social Security source.")
        doc_ids.add(doc);benefits+=cents(row["net_benefits_box5"],True);ss_wh+=cents(row["federal_withholding"])
    need(benefits>=0,"Negative aggregate net benefits need Pub. 915 repayment workpaper.")
    for k in ("4a","4b","5a","5b"):l[k]=cents(r["return_line_candidates"]["1040."+k])
    other=sum(l[k] for k in ("1z","2b","3b","4b","5b","7a","8"))
    ss=social_security(benefits,other,l["2a"],ss_adj,status,apart)
    l["6a"]=benefits;l["6b"]=cents(ss["taxable_benefits"])
    l["9"]=other+l["6b"];a["26"]=sum(a.values());l["10"]=a["26"];l["11a"]=l["9"]-l["10"]
    l["11b"]=l["11a"]
    # Independent controls reconcile calculated lines as well as total
    # income, adjustments, AGI, withholding and both upstream inventories.
    withholding=ss_wh+cents(r["return_line_candidates"]["1040.25b.retirement_component"])
    expected={**l,**{"s1."+k:v for k,v in a.items()},"25b.retirement_and_ss":withholding}
    c=current["controls"];shape(c,CONTROL);reviewed(c["reviewed"])
    ctl=ident(c["source_document_id"]);need(ctl not in doc_ids and ctl not in payroll_docs,"Circular income control source.")
    shape(c["totals"],tuple(expected))
    need(all(cents(c["totals"][k],k in ("7a","8","9","11a","11b"))==v for k,v in expected.items()),
         "Independent income/AGI controls do not reconcile.")
    return {"schema":"taxora/income-workpaper/1","version":VERSION,"tax_year":2025,"client_id":current["client_id"],
        "revision_id":current["revision_id"],"filing_status":status,"input_digests":dict(trusted),
        "sources":dict(SOURCES),"1040_line_candidates":money(l),"schedule1_adjustment_candidates":money(a),
        "social_security":ss,"retirement":r,"payroll":p["return_line_candidates"],
        "withholding_candidates":{"1040.25b.retirement_and_ss_component":usd(withholding)},
        "source_trace":trace,"control_source_document_id":ctl,
        "diagnostics":[{"code":"INCOME.PARTIAL","severity":"error","message":"Reviewed income and AGI candidates only; no final return or eligibility admission."}],
        "can_finalize":False,"can_file":False,"can_efile":False}

def verify_deduction_request(income_result,deduction_request):
    need(all(income_result[k]==deduction_request[k] for k in ("tax_year","client_id","revision_id","filing_status")),
         "Income and deduction return identity mismatch.")
    need(cents(income_result["1040_line_candidates"]["11a"],True)==cents(deduction_request["agi"],True),
         "Deduction AGI differs from the recomputed income workpaper.")
    roster={v["owner_id"]:v["role"] for v in deduction_request["people"]}
    need(roster==income_result["retirement"]["people"],"Deduction and income person rosters differ.")

def calculate_with_deductions(current,retirement_current,retirement_prior,payroll_request,deduction_request,trusted,schedule_se=None,se_owner=None):
    shape(trusted,("income","retirement","retirement_prior","payroll","deductions"))
    i=calculate(current,retirement_current,retirement_prior,payroll_request,{k:trusted[k] for k in ("income","retirement","retirement_prior","payroll")},schedule_se=schedule_se,se_owner=se_owner)
    d=deductions(deduction_request,trusted["deductions"])
    verify_deduction_request(i,deduction_request)
    return {"schema":"taxora/income-and-deductions-workpaper/1","tax_year":2025,
        "client_id":i["client_id"],"revision_id":i["revision_id"],"input_digests":dict(trusted),
        "income":i,"deductions":d,"return_line_candidates":d["return_line_candidates"],
        "income_before_qbi_unfloored":d["income_before_qbi_unfloored"],
        "can_finalize":False,"can_file":False,"can_efile":False}
