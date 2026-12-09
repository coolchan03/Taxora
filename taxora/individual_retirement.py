"""2025 reviewed retirement income: ordinary Form 8606 Parts I/II and pensions.

Amounts are exact cents. IRAs are pooled per owner, never per account or couple.
Reviewed complete domestic, personally owned traditional IRAs (including ordinary
SEP/SIMPLE only where no special treatment applies), no inherited IRA, QCD, RMD
correction, disaster/repayment, recharacterization, outstanding rollover, excess
contribution, cross-plan basis transfer or income-dependent IRA-deduction loop.
No inference of eligibility or filing, no calculation of retirement penalties.
"""
from .individual_payroll import WorkpaperError,cents,usd,digest,ident,reviewed,shape,rows,rate
from datetime import date
from fractions import Fraction
from .diagnostics import DiagnosticError, make

VERSION="2025.US.1040.retirement.1"
SOURCES={"8606":"https://www.irs.gov/pub/irs-prior/f8606--2025.pdf",
 "instructions_8606":"https://www.irs.gov/instructions/i8606",
 "1040":"https://www.irs.gov/instructions/i1040gi","590b":"https://www.irs.gov/publications/p590b",
 "575":"https://www.irs.gov/publications/p575"}
CURRENT=("schema","tax_year","client_id","revision_id","filing_status","people",
 "prior_revision_id","distributions","balances","contributions","pensions","controls",
 "no_circular_ira_deduction_reviewed","scope_reviewed")
PRIOR=("schema","tax_year","client_id","revision_id","filing_status","ira_basis","pensions","reviewed")
PERSON=("owner_id","role","age50_or_older")
DIST=("owner_id","document_id","kind","gross","federal_withholding","reviewed")
BAL=("owner_id","account_id","document_id","year_end_value","reviewed")
CONTR=("owner_id","document_id","paid_date","amount","reviewed")
OPEN=("owner_id","source_document_id","basis","reviewed")
PENSION=("owner_id","contract_id","document_id","gross","federal_withholding","starting_date",
 "age_at_start","joint_age_at_start","cost","months_paid","reviewed")
PENSION_OPEN=("owner_id","contract_id","source_document_id","starting_date","cost",
 "monthly_exclusion","recovered","reviewed")
KINDS=("traditional_cash","traditional_conversion","traditional_rollover","roth_qualified",
 "pension_fully_taxable","pension_rollover")
CONTROL_NAMES=(*KINDS,"pension_simplified_gross","federal_withholding","year_end_value",
 "nondeductible_paid_2025","nondeductible_paid_2026","opening_basis")
CONTROL=("owner_id","source_document_id","totals","reviewed")
STATUS={"single","mfj","mfs","hoh","qss"}


class IndividualRetirementError(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for reviewed retirement inputs."""

def need(ok,message):
    if not ok:
        raise IndividualRetirementError(make("blocker", "Form 8606", "retirement workpaper", message,
                                             "Correct the reviewed retirement input and recompute."))
def integer(n,lo,hi):
    need(type(n) is int and lo<=n<=hi,"Invalid reviewed integer input.")
    return n
def boolean(b):
    need(type(b) is bool,"Explicit boolean required.");return b
def iso(s):
    need(type(s) is str and len(s)==10,"ISO date required.")
    try:d=date.fromisoformat(s)
    except ValueError:
        raise IndividualRetirementError(make("blocker", "Form 8606", "retirement workpaper", "Invalid date.",
                                             "Enter a valid ISO date in YYYY-MM-DD format.")) from None
    need(d.isoformat()==s,"ISO date required.");return d
def receipt(obj,fields,schema,year,pin,key):
    shape(obj,fields)
    need(obj["schema"]==schema and type(obj["tax_year"]) is int and obj["tax_year"]==year,
         "Unsupported year or schema.")
    need(type(pin) is str and digest(obj)==pin,"Reviewed retirement source digest mismatch.")
    for k in ("client_id","revision_id"):ident(obj[k])
    need(type(obj["filing_status"]) is str and obj["filing_status"] in STATUS,"Unsupported filing status.")
    reviewed(obj[key])
def money(lines):
    return {str(k):usd(v) for k,v in lines.items()}

def owners(people,status):
    result={};roles=set()
    for p in rows(people,2):
        shape(p,PERSON);owner=ident(p["owner_id"]);role=p["role"]
        need(type(role) is str and role in ("taxpayer","spouse") and owner not in result and role not in roles,
             "Invalid or duplicate return owner.")
        roles.add(role);boolean(p["age50_or_older"]);result[owner]=dict(p)
    need(roles==({"taxpayer","spouse"} if status=="mfj" else {"taxpayer"}),"Filing status and owner roster disagree.")
    return result

def _pro_rata(basis,cash,conversion,fmv):
    denom=cash+conversion+fmv
    need(denom>0,"IRA distribution denominator is empty.")
    # Exact fraction for money; display ratio to 15 places. Allocate total
    # nontaxable cents across two buckets with largest remainder, preserving
    # basis and distribution limits at fractional-cent boundaries.
    frac=min(Fraction(1),Fraction(basis,denom))
    total=min(basis,cash+conversion,rate(cash+conversion,frac.numerator,frac.denominator))
    raw=[Fraction(n)*frac for n in (cash,conversion)]
    amounts=[x.numerator//x.denominator for x in raw]
    order=sorted(range(2),key=lambda i:(-(raw[i]-amounts[i]),i))
    for i in order[:total-sum(amounts)]:amounts[i]+=1
    need(sum(amounts)==total and 0<=amounts[0]<=cash and 0<=amounts[1]<=conversion,"IRA allocation inconsistency.")
    digits=rate(10**15,frac.numerator,frac.denominator)
    return amounts[0],amounts[1],f"{digits//10**15}.{digits%10**15:015d}"

def ira_workpaper(opening,in_year,late,cash,conversion,fmv):
    basis=opening+in_year+late;available=opening+in_year
    total=cash+conversion
    line={"1":in_year+late,"2":opening,"3":basis,"14":basis}
    part_i=bool(in_year or late or (cash and opening) or (conversion and opening and fmv))
    part_ii=conversion>0
    nt_cash=nt_conversion=0
    ratio=None
    if total:
        # If all IRAs are converted with no new nondeductible contributions,
        # Part II alone reports the reviewed opening basis. Declining account
        # values below remaining basis on complete closure require review.
        if not cash and conversion and not fmv and not (in_year or late):
            need(opening<=conversion,"Full conversion with unused basis requires separate review.")
            nt_conversion=opening
        elif part_i:
            nt_cash,nt_conversion,ratio=_pro_rata(available,cash,conversion,fmv)
            line.update({"4":late,"5":available,"6":fmv,"7":cash,"8":conversion,
                         "9":fmv+cash+conversion,"11":nt_conversion,"12":nt_cash,
                         "13":nt_cash+nt_conversion,"15a":cash-nt_cash,"15b":0,"15c":cash-nt_cash})
        elif opening:
            need(False,"Unsupported IRA basis scope.")
        line["14"]=basis-nt_cash-nt_conversion
    if part_ii:line.update({"16":conversion,"17":nt_conversion,"18":conversion-nt_conversion})
    if not part_i:
        # These are workpaper arithmetic, not literal required form fields.
        form={k:usd(line[k]) for k in ("16","17","18") if k in line}
    else:
        form=money(line)
        if ratio is not None:form["10"]=ratio
    return {"part_i_required_candidate":part_i,"part_ii_required_candidate":part_ii,
        "line_candidates":form,"opening_basis":usd(opening),"nondeductible_current":usd(in_year+late),
        "basis_available_for_2025_distributions":usd(available),"basis_recovered":usd(nt_cash+nt_conversion),
        "taxable_cash":usd(cash-nt_cash),"taxable_conversion":usd(conversion-nt_conversion),
        "ending_basis":usd(line["14"]),"next_year_candidate":{"tax_year":2026,"basis":usd(line["14"]),"reviewed":False}}

def pension_workpaper(r,opening):
    start=iso(r["starting_date"]);need(date(1998,1,1)<=start<=date(2025,12,31),"Only post-1997 simplified-method pensions supported.")
    cost=cents(r["cost"]);gross=cents(r["gross"]);months=integer(r["months_paid"],1,12)
    need(cost>0 and gross>0,"Positive reviewed contract cost and payments required.")
    age=integer(r["age_at_start"],1,120)
    joint=r["joint_age_at_start"]
    if joint is None:
        count=next(n for upper,n in ((55,360),(60,310),(65,260),(70,210),(120,160)) if age<=upper)
    else:
        total=age+integer(joint,1,120)
        count=next(n for upper,n in ((110,410),(120,360),(130,310),(140,260),(240,210)) if total<=upper)
    if start.year==2025:
        need(opening is None and months<=13-start.month,"New contract opening or payment months conflict.")
        monthly=rate(cost,1,count);recovered=0
    else:
        need(opening is not None,"Continuing contract requires reviewed prior worksheet.")
        need(opening["starting_date"]==r["starting_date"] and cents(opening["cost"])==cost,
             "Pension contract history differs.")
        monthly=cents(opening["monthly_exclusion"]);recovered=cents(opening["recovered"])
        need(monthly>0 and recovered<=cost,"Invalid reviewed prior pension cost recovery.")
    remaining=cost-recovered
    allowed=min(monthly*months,remaining)
    need(allowed<=gross,"Irregular pension payments require a separate worksheet.")
    line={"1":gross,"2":cost,"4":monthly,"5":monthly*months,"6":recovered,"7":remaining,
          "8":allowed,"9":gross-allowed,"10":recovered+allowed,"11":remaining-allowed}
    out=money(line)
    if start.year==2025:out["3"]=count
    return {"line_candidates":out,"table_periods":count,"taxable":usd(gross-allowed),
        "next_year_candidate":{"contract_id":r["contract_id"],"owner_id":r["owner_id"],
          "starting_date":r["starting_date"],"cost":usd(cost),"monthly_exclusion":usd(monthly),
          "recovered":usd(recovered+allowed),"tax_year":2026,"reviewed":False}}

def calculate(current,prior,trusted):
    shape(trusted,("current","prior"))
    receipt(current,CURRENT,"taxora/reviewed-retirement/1",2025,trusted["current"],"scope_reviewed")
    receipt(prior,PRIOR,"taxora/reviewed-retirement-opening/1",2024,trusted["prior"],"reviewed")
    need(current["client_id"]==prior["client_id"] and current["filing_status"]==prior["filing_status"]
         and ident(current["prior_revision_id"])==prior["revision_id"],"Retirement opening identity or revision mismatch.")
    reviewed(current["no_circular_ira_deduction_reviewed"])
    people=owners(current["people"],current["filing_status"])
    amounts={p:dict.fromkeys(CONTROL_NAMES,0) for p in people}
    doc_ids=set();account_ids=set();contracts=set();prior_people=set();opening_contracts={};trace=[]
    def register(r,fields,doc_key):
        shape(r,fields);reviewed(r["reviewed"])
        p=ident(r["owner_id"]);d=ident(r[doc_key])
        need(p in people and d not in doc_ids,"Wrong-owner or duplicate retirement evidence.")
        doc_ids.add(d);trace.append({"owner_id":p,"source_document_id":d});return p
    for r in rows(prior["ira_basis"],2):
        p=register(r,OPEN,"source_document_id")
        need(p not in prior_people,"Duplicate prior IRA owner basis.")
        prior_people.add(p);amounts[p]["opening_basis"]=cents(r["basis"])
    need(prior_people==set(people),"Explicit opening basis including zero required for every owner.")
    for r in rows(prior["pensions"],100):
        p=register(r,PENSION_OPEN,"source_document_id");cid=ident(r["contract_id"])
        need(cid not in opening_contracts,"Duplicate prior annuity contract.")
        opening_contracts[cid]=r
    for r in rows(current["distributions"]):
        p=register(r,DIST,"document_id");kind=r["kind"]
        need(type(kind) is str and kind in KINDS,"Unsupported or unclassified retirement distribution.")
        gross=cents(r["gross"]);wh=cents(r["federal_withholding"])
        need(gross>0 and wh<=gross,"Invalid gross distribution or withholding.")
        if kind in ("traditional_conversion","traditional_rollover","pension_rollover"):
            need(wh==0,"Only fully converted or fully rolled distributions with zero withholding admitted.")
        amounts[p][kind]+=gross;amounts[p]["federal_withholding"]+=wh
    for r in rows(current["balances"]):
        p=register(r,BAL,"document_id");aid=ident(r["account_id"])
        need(aid not in account_ids,"Duplicate IRA account valuation.")
        account_ids.add(aid);amounts[p]["year_end_value"]+=cents(r["year_end_value"])
    for r in rows(current["contributions"]):
        p=register(r,CONTR,"document_id");day=iso(r["paid_date"])
        need(date(2025,1,1)<=day<=date(2026,4,15),"Contribution outside admitted 2025 regular deadline.")
        v=cents(r["amount"]);need(v>0,"Empty contribution.")
        amounts[p]["nondeductible_paid_"+str(day.year)]+=v
    pension_out={};pension_tax=0;used_opening=set()
    for r in rows(current["pensions"],100):
        p=register(r,PENSION,"document_id");cid=ident(r["contract_id"])
        need(cid not in contracts,"Duplicate pension contract.")
        contracts.add(cid);op=opening_contracts.get(cid)
        if op is not None:
            need(op["owner_id"]==p,"Prior pension owner mismatch.");used_opening.add(cid)
        v=pension_workpaper(r,op)
        gross=cents(r["gross"]);wh=cents(r["federal_withholding"])
        need(wh<=gross,"Pension withholding exceeds gross.")
        amounts[p]["pension_simplified_gross"]+=gross;amounts[p]["federal_withholding"]+=wh
        pension_out[cid]=v;pension_tax+=cents(v["taxable"])
    need(used_opening==set(opening_contracts),"Missing prior contract; closure or transfer requires review.")
    controlled=set()
    for r in rows(current["controls"],2):
        p=register(r,CONTROL,"source_document_id");need(p not in controlled,"Duplicate owner control.")
        controlled.add(p);shape(r["totals"],CONTROL_NAMES)
        need(all(cents(r["totals"][k])==v for k,v in amounts[p].items()),"Independent retirement totals do not reconcile.")
    need(controlled==set(people),"Explicit independent control totals required for every owner.")
    ira_gross=ira_tax=pgross=ptax=withheld=0;ira_rollover=pension_rollover=False
    ira_by_person={}
    for p in sorted(people):
        a=amounts[p];in_year=a["nondeductible_paid_2025"];late=a["nondeductible_paid_2026"]
        need(in_year+late<=(800000 if people[p]["age50_or_older"] else 700000),
             "Nondeductible contributions exceed ordinary age-based annual cap.")
        # Traditional rollover is an ordinary full rollover within 2025,
        # not a basis transfer to an employer plan; destinations reviewed.
        v=ira_workpaper(a["opening_basis"],in_year,late,a["traditional_cash"],a["traditional_conversion"],a["year_end_value"])
        v["owner_id"]=p;v["source_totals"]=money(a);ira_by_person[p]=v
        ira_gross+=sum(a[k] for k in KINDS[:4])
        ira_tax+=cents(v["taxable_cash"])+cents(v["taxable_conversion"])
        pgross+=a["pension_fully_taxable"]+a["pension_rollover"]+a["pension_simplified_gross"]
        ptax+=a["pension_fully_taxable"]
        ira_rollover|=bool(a["traditional_rollover"]);pension_rollover|=bool(a["pension_rollover"])
        withheld+=a["federal_withholding"]
    ptax+=pension_tax
    return {"schema":"taxora/retirement-workpaper/1","version":VERSION,"tax_year":2025,
        "client_id":current["client_id"],"revision_id":current["revision_id"],"filing_status":current["filing_status"],
        "input_digests":dict(trusted),"people":{p:v["role"] for p,v in people.items()},"sources":dict(SOURCES),
        "ira_by_person":ira_by_person,"pensions":pension_out,
        "return_line_candidates":{"1040.4a":usd(ira_gross),"1040.4b":usd(ira_tax),
          "1040.5a":usd(pgross),"1040.5b":usd(ptax),"1040.25b.retirement_component":usd(withheld)},
        "presentation":{"4a_blank_if_fully_taxable":bool(ira_gross and ira_gross==ira_tax),
          "5a_blank_if_fully_taxable":bool(pgross and pgross==ptax),"4c_rollover":ira_rollover,"5c_rollover":pension_rollover},
        "source_trace":sorted(trace,key=lambda x:(x["owner_id"],x["source_document_id"])),
        "diagnostics":[{"code":"RETIREMENT.PARTIAL","severity":"error","message":"Review retirement classification, QCD and distribution/additional-tax applicability separately; not a return."}],
        "can_finalize":False,"can_file":False,"can_efile":False}


def review_record(record):
    """Validate a reviewed Form 8606/retirement record without weakening linkage checks."""
    if not isinstance(record, dict) or set(record) != {"current", "prior", "trusted"}:
        need(False, "Retirement review requires current, prior and trusted records.")
    return calculate(record["current"], record["prior"], record["trusted"])
