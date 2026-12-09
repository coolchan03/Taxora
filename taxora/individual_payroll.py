"""2025 ordinary Form 1040 employment-tax workpaper; exact cents, review only."""
import hashlib,json,re
from collections import defaultdict
from taxora.diagnostics import DiagnosticError, make
from .source_registry import get_source

VERSION="2025.US.1040.employment-tax.1"
SS_BASE=17610000
SS_MAX=1091820
LIMIT={"single":20000000,"mfj":25000000,"mfs":12500000,"hoh":20000000,"qss":20000000}
SOURCE_RECORDS={"SE":get_source("f1040sse",2025),
 "SE-instructions":get_source("i1040sse",2025),
 "8959":get_source("f8959",2025),
 "8959-instructions":get_source("i8959",2025),
 "excess-SS":get_source("i1040gi",2025)}
SOURCES={key:source.url for key,source in SOURCE_RECORDS.items()}
SOURCE_HASHES={key:source.sha256 for key,source in SOURCE_RECORDS.items()}
ROOT=("schema","tax_year","client_id","revision_id","filing_status","scope_reviewed","people","w2s","activities","controls")
W2=("document_id","owner_id","employer_id","box3","box4","box5","box6","box7","reviewed")
ACT=("document_id","owner_id","activity_id","source","net_se_income","reviewed")
TOTALS=("ss_wages_tips","ss_withheld","medicare_wages","medicare_withheld","farm_income","nonfarm_income")
CTRL=("owner_id","source_document_id",*TOTALS,"reviewed")
FARM={"schedule_f_34","1065_k1_14a_farm"}
NONFARM={"schedule_c_31","1065_k1_14a_nonfarm"}

class WorkpaperError(ValueError):
    """Controlled invalid-input error with a structured navigation diagnostic."""

    def __init__(self, message, *, line="input", fix=None):
        if not isinstance(message, str) or not message.strip():
            message = "Invalid reviewed workpaper input."
        if fix is None:
            fix = "Review the cited workpaper input and correct it before continuing."
        self.diagnostic = make("blocker", "Reviewed workpaper", line, message, fix)
        # Use ValueError directly: several specialized errors intentionally
        # multiply inherit DiagnosticError and WorkpaperError.
        ValueError.__init__(self, self.diagnostic.text())

def shape(v,keys):
    if type(v) is not dict or set(v)!=set(keys):
        raise WorkpaperError("Missing or unknown reviewed workpaper fields.")

def ident(v):
    if type(v) is not str or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}",v):
        raise WorkpaperError("Stable opaque identifier required.")
    return v

def reviewed(v):
    if v is not True: raise WorkpaperError("Explicit scope and source review required.")

def cents(v,signed=False):
    if type(v) is not str or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,2})?",v):
        raise WorkpaperError("Use bounded decimal dollar strings.")
    a,_,b=v.lstrip("-").partition(".")
    n=(int(a)*100+int(b.ljust(2,"0")))*(-1 if v.startswith("-") else 1)
    if n<0 and not signed: raise WorkpaperError("Negative wage or withholding amount.")
    return n

def usd(n):
    return ("-" if n<0 else "")+f"{abs(n)//100}.{abs(n)%100:02d}"

def rate(n,p,q):
    if n<0 or p<0 or q<=0: raise WorkpaperError("Invalid tax-rate operand.")
    return (2*n*p+q)//(2*q)

def digest(obj):
    try:
        return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
    except (TypeError,ValueError,OverflowError,RecursionError):
        raise WorkpaperError("Invalid review payload.") from None

def rows(v,limit=1000):
    if type(v) is not list or len(v)>limit: raise WorkpaperError("Explicit bounded source inventory required.")
    return v

def lines(v):
    return {str(k):usd(n) for k,n in v.items()}

def schedule_se(farm,nonfarm,ss):
    profit=farm+nonfarm
    adj=rate(profit,9235,10000) if profit>0 else profit
    # A fraction of a cent crossing the legal minimum needs rounding review.
    if profit>0 and adj>=40000 and profit*9235<40000*10000:
        raise WorkpaperError("Self-employment amount falls on the fractional-cent filing threshold; review rounding.")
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

def calculate(request,expected_digest):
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
        raise WorkpaperError("Unsupported exact year/schema.")
    if type(expected_digest) is not str or digest(request)!=expected_digest:
        raise WorkpaperError("Reviewed source digest mismatch.")
    for k in ("client_id","revision_id"): ident(request[k])
    status=request["filing_status"]
    if type(status) is not str or status not in LIMIT: raise WorkpaperError("Unsupported filing status.")
    reviewed(request["scope_reviewed"])
    people={}
    for p in rows(request["people"],2):
        shape(p,("owner_id","role")); owner=ident(p["owner_id"])
        if owner in people or p["role"] not in ("taxpayer","spouse") or p["role"] in people.values():
            raise WorkpaperError("Duplicate or invalid return person.")
        people[owner]=p["role"]
    if set(people.values())!=({"taxpayer","spouse"} if status=="mfj" else {"taxpayer"}):
        raise WorkpaperError("Return persons do not match filing status.")
    docs=set(); acts=set()
    sums={p:[0]*6 for p in people}
    groups={p:defaultdict(lambda:[0,0]) for p in people}
    refs={p:[] for p in people}
    def register(row):
        owner=ident(row["owner_id"]); doc=ident(row["document_id"])
        if owner not in people or doc in docs: raise WorkpaperError("Duplicate or wrong-person source.")
        docs.add(doc); refs[owner].append(doc)
        return owner
    for row in rows(request["w2s"]):
        shape(row,W2); reviewed(row["reviewed"]); p=register(row)
        emp=ident(row["employer_id"])
        ss=cents(row["box3"])+cents(row["box7"]); sw=cents(row["box4"])
        med=cents(row["box5"]); mw=cents(row["box6"])
        if ss>med or (not ss and sw) or (not med and mw):
            raise WorkpaperError("W-2 wages/withholding require special-scope or correction review.")
        for i,n in enumerate((ss,sw,med,mw)): sums[p][i]+=n
        groups[p][emp][0]+=ss; groups[p][emp][1]+=sw
    for row in rows(request["activities"]):
        shape(row,ACT); reviewed(row["reviewed"]); p=register(row)
        aid=ident(row["activity_id"]); kind=row["source"]
        if aid in acts: raise WorkpaperError("Duplicate activity.")
        acts.add(aid)
        if type(kind) is not str or kind not in FARM|NONFARM:
            raise WorkpaperError("Unsupported self-employment source.")
        sums[p][4 if kind in FARM else 5]+=cents(row["net_se_income"],True)
    control_people=set()
    for row in rows(request["controls"],2):
        shape(row,CTRL); reviewed(row["reviewed"]); p=ident(row["owner_id"])
        doc=ident(row["source_document_id"])
        if p not in people or p in control_people or doc in docs:
            raise WorkpaperError("Duplicate, circular, or wrong-person control.")
        control_people.add(p); docs.add(doc); refs[p].append(doc)
        if [cents(row[k],i>=4) for i,k in enumerate(TOTALS)]!=sums[p]:
            raise WorkpaperError("Independent controls do not reconcile to sources.")
    if control_people!=set(people): raise WorkpaperError("Every person requires explicit reviewed controls.")
    persons={}; issues=[{"code":"EMPLOYMENT.PARTIAL","severity":"error",
        "message":"Partial calculation workpaper only; cannot finalize or file."}]
    combined_se=combined_med=combined_mw=se_tax=deduction=credit_total=correction_total=0
    def issue(code,p):
        issues.append({"code":code,"severity":"error","owner_id":p,
                       "message":"Review employer-specific payroll or withholding correction before admitting credit."})
    for p in sorted(people):
        ss,sw,med,mw,farm,nonfarm=sums[p]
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
        "sources":dict(SOURCES),"source_hashes":dict(SOURCE_HASHES),"persons":persons,
        "form8959":{"line_candidates":lines(m),"required_candidate":required,"skip_lines":skip},
        "return_line_candidates":{"schedule1.15":usd(deduction),"schedule2.4":usd(se_tax),"schedule2.11":usd(m[18]),
            "1040.25c.additional_medicare_component":usd(m[24]),"schedule3.11":usd(credit_total)},
        "employer_correction_not_return_credit":usd(correction_total),"diagnostics":issues,
        "can_finalize":False,"can_file":False,"can_efile":False}

class PayrollDiagnosticError(DiagnosticError, WorkpaperError):
    """Structured payroll refusal with legacy WorkpaperError compatibility."""

def review_record(record):
    """Validate and calculate a reviewed employment-tax record."""
    if not isinstance(record, dict) or set(record) != {"request", "source_digest"}:
        raise PayrollDiagnosticError(make("blocker", "Employment tax", "review record",
            "Reviewed employment tax requires request and source_digest fields.",
            "Provide exactly the reviewed payroll request and its source digest."))
    request, expected = record["request"], record["source_digest"]
    if not isinstance(request, dict) or not isinstance(expected, str):
        raise PayrollDiagnosticError(make("blocker", "Employment tax", "review record",
            "Employment-tax review record has invalid field types.",
            "Provide a request object and a text source digest."))
    return calculate_with_diagnostics(request, expected)


def calculate_with_diagnostics(request, expected_digest):
    """Run payroll and expose its existing diagnostic as a typed refusal."""
    try:
        return calculate(request, expected_digest)
    except WorkpaperError as exc:
        raise PayrollDiagnosticError(exc.diagnostic) from exc


def load_json(path):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise WorkpaperError("Duplicate JSON field.")
            result[k]=v
        return result
    def reject(_): raise WorkpaperError("Noninteger JSON number.")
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
