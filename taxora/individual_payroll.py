"""2025 ordinary Form 1040 employment-tax workpaper; exact cents, review only."""
import hashlib,json,re
from collections import defaultdict

from .diagnostics import make

VERSION="2025.US.1040.employment-tax.1"
SS_BASE=17610000
SS_MAX=1091820
LIMIT={"single":20000000,"mfj":25000000,"mfs":12500000,"hoh":20000000,"qss":20000000}
SOURCES={"SE":"https://www.irs.gov/pub/irs-prior/f1040sse--2025.pdf",
 "SE-instructions":"https://www.irs.gov/pub/irs-prior/i1040sse--2025.pdf",
 "8959":"https://www.irs.gov/pub/irs-prior/f8959--2025.pdf",
 "8959-instructions":"https://www.irs.gov/pub/irs-prior/i8959--2025.pdf",
 "excess-SS":"https://www.irs.gov/instructions/i1040gi"}
ROOT=("schema","tax_year","client_id","revision_id","filing_status","scope_reviewed","people","w2s","activities","controls")
W2=("document_id","owner_id","employer_id","box3","box4","box5","box6","box7","reviewed")
ACT=("document_id","owner_id","activity_id","source","net_se_income","reviewed")
TOTALS=("ss_wages_tips","ss_withheld","medicare_wages","medicare_withheld","farm_income","nonfarm_income")
CTRL=("owner_id","source_document_id",*TOTALS,"reviewed")
FARM={"schedule_f_34","1065_k1_14a_farm"}
NONFARM={"schedule_c_31","1065_k1_14a_nonfarm"}

class WorkpaperError(ValueError):
    """Controlled, non-sensitive invalid-input error.

    diagnostic, when present, names the form, line and fix (see guided()). str(error) is
    always the message alone.
    """

    def __init__(self, *args, diagnostic=None):
        super().__init__(*args)
        self.diagnostic = diagnostic


def guided(form, line, message, fix, target=None):
    """WorkpaperError carrying a blocker diagnostic; the counterpart of diagnostics.refuse."""
    return WorkpaperError(message, diagnostic=make("blocker", form, line, message, fix, target))

def shape(v,keys):
    if type(v) is not dict or set(v)!=set(keys):
        raise guided("Form 1040", "Workpaper fields",
            "Missing or unknown reviewed workpaper fields.",
            "Supply exactly the fields this workpaper record defines; remove extra ones and add missing ones.")

def ident(v):
    if type(v) is not str or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",v):
        raise guided("Form 1040", "Identifier",
            "Stable opaque identifier required.",
            "Use 1 to 160 characters from letters, digits, underscore, period, colon and hyphen.")
    return v

def reviewed(v):
    if v is not True: raise guided("Form 1040", "Review flag",
                          "Explicit scope and source review required.",
                          "Review the scope and source, then set the reviewed flag to true.")

def cents(v,signed=False):
    if type(v) is not str or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?",v):
        raise guided("Form 1040", "Amount",
            "Use bounded decimal dollar strings.",
            "Enter the amount as a decimal string such as \"1234.56\", with at most 12 whole digits and 2 decimals.")
    a,_,b=v.lstrip("-").partition(".")
    n=(int(a)*100+int(b.ljust(2,"0")))*(-1 if v.startswith("-") else 1)
    if n<0 and not signed: raise guided("Form 1040", "Amount",
                               "Negative wage or withholding amount.",
                               "Enter a zero or positive amount; correct the source wage or withholding record.")
    return n

def usd(n):
    return ("-" if n<0 else "")+f"{abs(n)//100}.{abs(n)%100:02d}"

def rate(n,p,q):
    if n<0 or p<0 or q<=0: raise guided("Form 1040", "Rate operand",
                               "Invalid tax-rate operand.",
                               "Supply non-negative amounts and rate with a positive divisor.")
    return (2*n*p+q)//(2*q)

def digest(obj):
    try:
        return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
    except (TypeError,ValueError,OverflowError,RecursionError):
        raise guided("Form 1040", "Request payload",
            "Invalid review payload.",
            "Supply a JSON-serializable request with finite numbers and ordinary nesting.") from None

def rows(v,limit=1000):
    if type(v) is not list or len(v)>limit: raise guided("Form 1040", "Source inventory",
                                                "Explicit bounded source inventory required.",
                                                "Supply a list no longer than the workpaper limit.")
    return v

def lines(v):
    return {str(k):usd(n) for k,n in v.items()}

def schedule_se(farm,nonfarm,ss):
    profit=farm+nonfarm
    adj=rate(profit,9235,10000) if profit>0 else profit
    # A fraction of a cent crossing the legal minimum needs rounding review.
    if profit>0 and adj>=40000 and profit*9235<40000*10000:
        raise guided("Schedule SE", "Line 4c",
            "Self-employment amount falls on the fractional-cent filing threshold; review rounding.",
            "Review the self-employment earnings rounding at the filing threshold with a preparer.")
    required=adj>=40000
    taxable=adj if required else 0
    remaining=max(0,SS_BASE-ss)
    s=rate(min(taxable,remaining),124,1000)
    m=rate(taxable,29,1000)
    result={"1a":farm,"1b":0,"2":nonfarm,"3":profit,"4a":adj,"4b":0,"4c":adj,
            "5a":0,"5b":0,"6":taxable,"7":SS_BASE,"8a":ss,"8b":0,"8c":0,"8d":ss,
            "9":remaining,"10":s,"11":m,"12":s+m,"13":rate(s+m,1,2)}
    skip=[]
    if not required: skip=["5a","5b","6","7","8a","8b","8c","8d","9","10","11","12","13"]
    elif ss>=SS_BASE: skip=["8b","8c","8d","9","10"]
    return result,required,skip

def joined_schedule_se(result,farm,nonfarm,ss):
    """Schedule SE lines from a reviewed schedule_se() result (no farm; line 8a must equal W-2 SS wages)."""
    if type(result) is not dict or result.get("form")!="Schedule SE" or type(result.get("lines")) is not dict:
        raise guided("Schedule SE", "Input",
            "Schedule SE input must be the result of taxora.schedule_se.schedule_se.",
            "Pass the result returned by taxora.schedule_se.schedule_se.")
    L=result["lines"]
    need=("3","4a","4c","6","8a","9","10","11","12","13")
    if any(k not in L for k in need): raise guided("Schedule SE", "Lines",
                                          "Schedule SE result is missing required lines.",
                                          "Rebuild the result with taxora.schedule_se.schedule_se so every required line is present.")
    v={k:cents(L[k],True) for k in L}
    if v.get("1a",0) or v.get("1b",0) or farm: raise guided("Schedule SE", "Lines 1a, 1b",
                                                   "Joined Schedule SE supports nonfarm income only.",
                                                   "Use the joined route only for nonfarm self-employment with no farm income.")
    if v["8a"]!=ss: raise guided("Schedule SE", "Line 8a",
                        "Schedule SE line 8a must equal W-2 Social Security wages.",
                        "Rebuild Schedule SE with line 8a equal to this person's W-2 box 3 and 7 Social Security wages.")
    required=v["4c"]>=40000
    if required and (v["6"]!=v["4c"] or v["12"]!=v["10"]+v["11"] or v["13"]!=rate(v["12"],1,2)):
        raise guided("Schedule SE", "Lines 4c to 13",
            "Schedule SE result does not foot.",
            "Recompute Schedule SE with taxora.schedule_se.schedule_se; do not edit its lines.")
    if not required and (v["12"] or v["13"]): raise guided("Schedule SE", "Line 12",
                                                  "Schedule SE tax below the $400 threshold.",
                                                  "Leave lines 12 and 13 at zero when line 4c is below $400.")
    skip=[]
    if not required: skip=["5a","5b","6","7","8a","8b","8c","8d","9","10","11","12","13"]
    elif ss>=SS_BASE: skip=["8b","8c","8d","9","10"]
    return {"6":v["6"],"12":v["12"],"13":v["13"]},required,skip

def form8959(status,wages,se,withheld):
    t=LIMIT[status]; excess=max(0,wages-t); remaining=max(0,t-wages)
    se_excess=max(0,se-remaining); tw=rate(excess,9,1000); ts=rate(se_excess,9,1000)
    regular=rate(wages,145,10000); additional=max(0,withheld-regular)
    result={1:wages,2:0,3:0,4:wages,5:t,6:excess,7:tw,8:se,9:t,10:wages,11:remaining,
            12:se_excess,13:ts,14:0,15:t,16:0,17:0,18:tw+ts,19:withheld,20:wages,
            21:regular,22:additional,23:0,24:additional}
    skip=[]
    if not wages: skip.extend(range(1,8))
    if not se: skip.extend(range(8,14))
    skip.extend(range(14,18))
    if not wages and not withheld: skip.extend(range(19,25))
    return result,bool(excess or se_excess or additional),list(map(str,skip))

def calculate(request,expected_digest,se_results=None):
    """Reviewed domestic calendar 2025 resident 1040, actual method only.

    Excludes clergy/church, optional methods, CRP, SS/Medicare exemptions,
    international/territory and community-property allocations, RRTA,
    Forms 4137/8919, W-2 box 12 A/B/M/N, common paymaster/predecessor issues,
    corrected/duplicate forms, and other special payroll treatments.
    Digest is a stale-payload guard, not authentication. Independent control
    totals and stable employer/owner identities must come from reviewed storage.
    """
    shape(request,ROOT)
    if request["schema"]!="taxora/reviewed-employment-tax/1" or type(request["tax_year"]) is not int or request["tax_year"]!=2025:
        raise guided("Form 1040", "Schema and tax year",
            "Unsupported exact year/schema.",
            "Use schema taxora/reviewed-employment-tax/1 with tax_year 2025.")
    if type(expected_digest) is not str or digest(request)!=expected_digest:
        raise guided("Form 1040", "Source digest",
            "Reviewed source digest mismatch.",
            "Recompute the digest from the reviewed request, or restore the request that matches the trusted digest.")
    for k in ("client_id","revision_id"): ident(request[k])
    status=request["filing_status"]
    if type(status) is not str or status not in LIMIT: raise guided("Form 1040", "Filing status",
                                                           "Unsupported filing status.",
                                                           "Enter single, mfj, mfs, hoh or qss.")
    reviewed(request["scope_reviewed"])
    people={}
    for p in rows(request["people"],2):
        shape(p,("owner_id","role")); owner=ident(p["owner_id"])
        if owner in people or p["role"] not in ("taxpayer","spouse") or p["role"] in people.values():
            raise guided("Form 1040", "Return persons",
                "Duplicate or invalid return person.",
                "List each person once with a unique owner_id and role taxpayer or spouse.")
        people[owner]=p["role"]
    if set(people.values())!=({"taxpayer","spouse"} if status=="mfj" else {"taxpayer"}):
        raise guided("Form 1040", "Return persons",
            "Return persons do not match filing status.",
            "List a taxpayer and spouse for mfj; only a taxpayer otherwise.")
    docs=set(); acts=set(); act_owners=set()
    se_results=dict(se_results or {})
    if set(se_results)-set(people): raise guided("Schedule SE", "Owner",
                                        "Schedule SE result for an unknown return person.",
                                        "Attach Schedule SE results only under owner_id values listed in people.")
    sums={p:[0]*6 for p in people}
    groups={p:defaultdict(lambda:[0,0]) for p in people}
    refs={p:[] for p in people}
    def register(row):
        owner=ident(row["owner_id"]); doc=ident(row["document_id"])
        if owner not in people or doc in docs: raise guided("Form 1040", "Source documents",
                                                   "Duplicate or wrong-person source.",
                                                   "Give each source a unique document_id and an owner_id listed in people.")
        docs.add(doc); refs[owner].append(doc)
        return owner
    for row in rows(request["w2s"]):
        shape(row,W2); reviewed(row["reviewed"]); p=register(row)
        emp=ident(row["employer_id"])
        ss=cents(row["box3"])+cents(row["box7"]); sw=cents(row["box4"])
        med=cents(row["box5"]); mw=cents(row["box6"])
        if ss>med or (not ss and sw) or (not med and mw):
            raise guided("Form 1040", "W-2 boxes 3 to 6",
                "W-2 wages/withholding require special-scope or correction review.",
                "Check the W-2 wage and withholding boxes; a correction or special case needs preparer review.")
        for i,n in enumerate((ss,sw,med,mw)): sums[p][i]+=n
        groups[p][emp][0]+=ss; groups[p][emp][1]+=sw
    for row in rows(request["activities"]):
        shape(row,ACT); reviewed(row["reviewed"]); p=register(row)
        aid=ident(row["activity_id"]); kind=row["source"]
        if aid in acts: raise guided("Form 1040", "Self-employment activities",
                            "Duplicate activity.",
                            "List each activity_id once.")
        acts.add(aid)
        if type(kind) is not str or kind not in FARM|NONFARM:
            raise guided("Form 1040", "Self-employment source",
                "Unsupported self-employment source.",
                "Use one of the supported farm or nonfarm activity source codes.")
        sums[p][4 if kind in FARM else 5]+=cents(row["net_se_income"],True)
        act_owners.add(p)
    control_people=set()
    for row in rows(request["controls"],2):
        shape(row,CTRL); reviewed(row["reviewed"]); p=ident(row["owner_id"])
        doc=ident(row["source_document_id"])
        if p not in people or p in control_people or doc in docs:
            raise guided("Form 1040", "Controls",
                "Duplicate, circular, or wrong-person control.",
                "Give each person one control with its own source_document_id not used by another source.")
        control_people.add(p); docs.add(doc); refs[p].append(doc)
        if [cents(row[k],i>=4) for i,k in enumerate(TOTALS)]!=sums[p]:
            raise guided("Form 1040", "Controls",
                "Independent controls do not reconcile to sources.",
                "Make each person's control totals equal the sum of that person's W-2 and activity sources.")
    if control_people!=set(people): raise guided("Form 1040", "Controls",
                                        "Every person requires explicit reviewed controls.",
                                        "Add a reviewed control for every person listed in people.")
    persons={}; issues=[{"code":"EMPLOYMENT.PARTIAL","severity":"error",
        "message":"Partial calculation workpaper only; cannot finalize or file."}]
    combined_se=combined_med=combined_mw=se_tax=deduction=credit_total=correction_total=0
    def issue(code,p):
        issues.append({"code":code,"severity":"error","owner_id":p,
                       "message":"Review employer-specific payroll or withholding correction before admitting credit."})
    for p in sorted(people):
        ss,sw,med,mw,farm,nonfarm=sums[p]
        if p in se_results:
            # Joined Schedule SE result (Schedule C line 31 is its line 2). Activity rows for
            # this person would count the same income twice, so they are refused.
            if p in act_owners: raise guided("Schedule SE", "Line 2",
                                    "Double entry: self-employment activity rows and a Schedule SE result for the same person.",
                                    "Remove the self-employment activity rows for this person, or remove their Schedule SE result.")
            se,required,skip=joined_schedule_se(se_results[p],farm,nonfarm,ss)
        else:
            se,required,skip=schedule_se(farm,nonfarm,ss)
        combined_se+=se["6"]; combined_med+=med; combined_mw+=mw
        se_tax+=se["12"]; deduction+=se["13"]
        g=groups[p]
        capped=sum(min(SS_MAX,x[1]) for x in g.values())
        correction=sum(max(0,x[1]-SS_MAX) for x in g.values())
        credit=max(0,capped-SS_MAX) if len(g)>1 and ss>SS_BASE else 0
        if correction: issue("EMPLOYMENT.EMPLOYER_EXCESS",p)
        if any(x[0]>SS_BASE for x in g.values()): issue("EMPLOYMENT.EMPLOYER_WAGE_BASE",p)
        if capped>SS_MAX and ss<=SS_BASE: issue("EMPLOYMENT.WITHHOLDING_REVIEW",p)
        credit_total+=credit; correction_total+=correction
        persons[p]={"role":people[p],"schedule_se":{"line_candidates":lines(se),"required_candidate":required,"skip_lines":skip},
            "excess_ss":{"employer_count":len(g),"actual_withholding":usd(sw),"capped_withholding":usd(capped),
                         "credit_candidate":usd(credit),"employer_correction_candidate":usd(correction),
                         "by_employer":{k:{"ss_wages_tips":usd(v[0]),"withholding":usd(v[1])} for k,v in sorted(g.items())}},
            "source_document_ids":sorted(refs[p])}
    m,required,skip=form8959(status,combined_med,combined_se,combined_mw)
    return {"schema":"taxora/employment-tax-workpaper/1","tax_year":2025,"version":VERSION,
        "client_id":request["client_id"],"revision_id":request["revision_id"],"input_digest":expected_digest,
        "sources":dict(SOURCES),"persons":persons,"form8959":{"line_candidates":lines(m),"required_candidate":required,"skip_lines":skip},
        "return_line_candidates":{"schedule1.15":usd(deduction),"schedule2.4":usd(se_tax),"schedule2.11":usd(m[18]),
            "1040.25c.additional_medicare_component":usd(m[24]),"schedule3.11":usd(credit_total)},
        "employer_correction_not_return_credit":usd(correction_total),"diagnostics":issues,
        "can_finalize":False,"can_file":False,"can_efile":False}

def load_json(path):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise guided("Form 1040", "Request JSON",
                                "Duplicate JSON field.",
                                "Remove the duplicated key from the JSON object.")
            result[k]=v
        return result
    def reject(_): raise guided("Form 1040", "Request JSON",
                       "Noninteger JSON number.",
                       "Write every amount as a decimal string; remove floating-point and special numbers from the JSON.")
    with open(path,encoding="utf-8") as f:
        return json.load(f,object_pairs_hook=pairs,parse_float=reject,parse_constant=reject)

def main(argv=None):
    import argparse,sys
    ap=argparse.ArgumentParser(description="Reviewed 2025 employment-tax workpaper")
    ap.add_argument("reviewed_json"); ap.add_argument("--digest",required=True)
    args=ap.parse_args(argv)
    try:
        print(json.dumps(calculate(load_json(args.reviewed_json),args.digest),indent=2))
        return 0
    except (WorkpaperError,ValueError,OSError):
        print("Invalid or unreviewed employment-tax request.",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
