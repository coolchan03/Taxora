"""Reviewed 2025 Form 1040 standard deduction and Schedule 1-A workpaper.

No eligibility inference from raw W-2s, VINs, identity numbers or job titles.
Only reviewed qualifying amounts enter; no automatic election, posting or filing.
Ordinary full-year resident cases, both spouses alive at year end where applicable.
"""
from datetime import date
from .individual_payroll import WorkpaperError, cents, usd, digest
from .diagnostics import DiagnosticError, make

VERSION = "2025.US.1040.deductions.1"
SOURCES = (
    "https://www.irs.gov/instructions/i1040gi#en_US_2025_publink1000256286",
    "https://www.irs.gov/pub/irs-prior/f1040s1a--2025.pdf",
)
BASE = {"single":1575000,"mfs":1575000,"mfj":3150000,"qss":3150000,"hoh":2362500}
PEOPLE = {"owner_id","role","birth_date","blind_qualified","can_be_claimed","valid_ssn","reviewed"}
FIELDS = {"schema","tax_year","client_id","revision_id","source_document_id","filing_status",
          "scope_reviewed","agi","magi","people","standard","employee_tips","business_tips","overtime","vehicles"}
STD = {"method","itemized_allowed","dependent_earned_income","mfs_spouse_itemizes",
       "mfs_spouse_additional_boxes","mfs_spouse_eligible_reviewed","reviewed"}
EMP = {"owner_id","source_document_id","qualified_box7","qualified_4137_row_a","reviewed"}
BUS = {"owner_id","source_document_id","qualified_tips","net_trade_profit","reviewed"}
OT = {"owner_id","source_document_id","kind","qualified_premium","reviewed"}
CAR = {"owner_id","source_document_id","vehicle_id","qualified_interest","deducted_elsewhere","reviewed"}


class IndividualDeductionsError(DiagnosticError, WorkpaperError):
    """Backward-compatible structured refusal for reviewed Form 1040 deductions."""

def need(ok, message):
    if not ok:
        raise IndividualDeductionsError(make("blocker", "Form 1040", "12e / Schedule 1-A", message,
                                             "Correct the reviewed deductions workpaper input and recompute."))

def obj(v, fields):
    need(type(v) is dict and set(v) == fields,"unexpected or missing workpaper fields")

def flag(v):
    need(type(v) is bool,"boolean required")
    return v

def review(v):
    need(v is True,"reviewed qualification and scope required")

def ident(v):
    need(type(v) is str and 0 < len(v) <= 128 and v == v.strip() and all(32 < ord(c) < 127 for c in v),
         "opaque nonempty identifier required")
    return v

def cash(v, signed=False):
    n = cents(v, signed)
    need(abs(n) <= 10**14,"amount outside supported range")
    return n

def age65(v):
    need(type(v) is str and len(v)==10,"reviewed ISO birth date required")
    try:
        d=date.fromisoformat(v)
    except ValueError:
        raise IndividualDeductionsError(make("blocker", "Form 1040", "Schedule 1-A", "invalid birth date",
                                             "Enter a valid ISO birth date in YYYY-MM-DD format.")) from None
    need(d.isoformat()==v and date(1900,1,1)<=d<=date(2025,12,31),"birth date outside supported scope")
    return d < date(1961,1,2)

def rows(value, fields, owners, maximum):
    need(type(value) is list and len(value)<=maximum,"record list exceeds reviewed scope")
    seen=set()
    for r in value:
        obj(r,fields); review(r["reviewed"])
        owner=ident(r["owner_id"]); source=ident(r["source_document_id"])
        need(owner in owners,"source owner outside return")
        need(source not in seen,"duplicate source document in deduction category")
        seen.add(source)
        yield r

def calculate(request, expected_digest):
    obj(request,FIELDS)
    need(type(expected_digest) is str and digest(request)==expected_digest,"request digest mismatch")
    need(request["schema"]=="taxora/reviewed-1040-deductions/1" and type(request["tax_year"]) is int
         and request["tax_year"]==2025,"only reviewed 2025 requests supported")
    review(request["scope_reviewed"])
    for k in ("client_id","revision_id","source_document_id"):
        ident(request[k])
    status=request["filing_status"]
    need(type(status) is str and status in BASE,"unsupported filing status")
    joint=status=="mfj"
    agi=cash(request["agi"],True); magi=cash(request["magi"],True)
    need(agi==magi,"foreign or territorial MAGI adjustments require separate reviewed workpaper")
    p=request["people"]
    need(type(p) is list and len(p)==(2 if joint else 1),"incorrect return roster")
    owners={}; roles=set()
    for person in p:
        obj(person,PEOPLE); review(person["reviewed"])
        owner=ident(person["owner_id"]); role=person["role"]
        need(type(role) is str and role in (("taxpayer","spouse") if joint else ("taxpayer",))
             and role not in roles and owner not in owners,"invalid or duplicate return person")
        roles.add(role)
        owners[owner]={"role":role,"senior":age65(person["birth_date"]),
                       "blind":flag(person["blind_qualified"]),"dependent":flag(person["can_be_claimed"]),
                       "ssn":flag(person["valid_ssn"])}
    need("taxpayer" in roles,"taxpayer missing")
    s=request["standard"]; obj(s,STD); review(s["reviewed"])
    method=s["method"]
    need(method in ("standard","itemized"),"explicit deduction method required")
    itemized=cash(s["itemized_allowed"])
    earned=cash(s["dependent_earned_income"],True)
    spouse_item=flag(s["mfs_spouse_itemizes"])
    spouse_boxes=s["mfs_spouse_additional_boxes"]
    need(type(spouse_boxes) is int and 0<=spouse_boxes<=2,"invalid MFS spouse checkbox count")
    spouse_review=flag(s["mfs_spouse_eligible_reviewed"])
    need(status=="mfs" or not (spouse_item or spouse_boxes or spouse_review),"MFS facts on other return")
    need(not spouse_boxes or spouse_review,"MFS spouse additional amount requires reviewed eligibility")
    dependent=any(x["dependent"] for x in owners.values())
    need(not (dependent and status=="qss"),"dependent surviving spouse requires separate review")
    regular=BASE[status]
    basic=min(regular,max(135000,earned+45000)) if dependent else regular
    count=sum(int(x["senior"])+int(x["blind"]) for x in owners.values())+spouse_boxes
    extra=count*(200000 if status in ("single","hoh") else 160000)
    std=0 if spouse_item else basic+extra
    selected=std if method=="standard" else itemized

    ea=eb=bt=ow=on=0
    source_records=[]
    # The single-employer / single-occupation rules are expressly limited here.
    for r in rows(request["employee_tips"],EMP,owners,1):
        need(status!="mfs" and owners[r["owner_id"]]["ssn"],"tip claimant not eligible")
        ea=cash(r["qualified_box7"]); eb=cash(r["qualified_4137_row_a"])
        source_records.append(("employee_tips",r["source_document_id"]))
    for r in rows(request["business_tips"],BUS,owners,1):
        need(status!="mfs" and owners[r["owner_id"]]["ssn"],"business tip claimant not eligible")
        bt=min(cash(r["qualified_tips"]),max(0,cash(r["net_trade_profit"],True)))
        source_records.append(("business_tips",r["source_document_id"]))
    for r in rows(request["overtime"],OT,owners,100):
        need(status!="mfs" and owners[r["owner_id"]]["ssn"],"overtime claimant not eligible")
        need(r["kind"] in ("w2","1099"),"unsupported overtime source")
        v=cash(r["qualified_premium"])
        if r["kind"]=="w2": ow+=v
        else: on+=v
        source_records.append(("overtime",r["source_document_id"]))
    vehicles=[]; vins=set(); car_total=0
    for r in rows(request["vehicles"],CAR,owners,2):
        vehicle=ident(r["vehicle_id"])
        need(vehicle not in vins,"duplicate vehicle")
        vins.add(vehicle)
        paid=cash(r["qualified_interest"]); deducted=cash(r["deducted_elsewhere"])
        need(deducted<=paid,"interest already deducted exceeds qualified interest")
        remaining=paid-deducted; car_total+=remaining
        vehicles.append({"vehicle_id":vehicle,"source_document_id":r["source_document_id"],
                         "column_ii":usd(deducted),"column_iii":usd(remaining)})
        source_records.append(("vehicle_interest",r["source_document_id"]))

    l={"1":agi,"2a":0,"2b":0,"2c":0,"2d":0,"2e":0,"3":magi,
       "4a":ea,"4b":eb,"4c":max(ea,eb),"5":bt}
    l["6"]=l["4c"]+bt; l["7"]=min(2500000,l["6"]); l["8"]=magi
    l["9"]=30000000 if joint else 15000000
    l["10"]=magi-l["9"]; tipsteps=max(0,l["10"])//100000
    l["12"]=tipsteps*10000; l["13"]=max(0,l["7"]-l["12"])
    l["14a"]=ow; l["14b"]=on; l["14c"]=ow+on
    l["15"]=min(2500000 if joint else 1250000,l["14c"])
    l["16"]=magi; l["17"]=l["9"]; l["18"]=magi-l["17"]
    otsteps=max(0,l["18"])//100000
    l["20"]=otsteps*10000; l["21"]=max(0,l["15"]-l["20"])
    l["23"]=car_total; l["24"]=min(1000000,car_total); l["25"]=magi
    l["26"]=20000000 if joint else 10000000
    l["27"]=magi-l["26"]; carsteps=(max(0,l["27"])+99999)//100000
    l["29"]=carsteps*20000; l["30"]=max(0,l["24"]-l["29"])
    l["31"]=magi; l["32"]=15000000 if joint else 7500000
    l["33"]=magi-l["32"]; l["34"]=(max(0,l["33"])*6+50)//100
    l["35"]=max(0,600000-l["34"])
    l["36a"]=l["36b"]=0
    for x in owners.values():
        if status!="mfs" and x["senior"] and x["ssn"]:
            l["36a" if x["role"]=="taxpayer" else "36b"]=l["35"]
    l["37"]=l["36a"]+l["36b"]; l["38"]=sum(l[k] for k in ("13","21","30","37"))
    lines={k:usd(v) for k,v in l.items()}
    lines.update({"11":tipsteps,"19":otsteps,"28":carsteps})
    return {"schema":"taxora/1040-deductions-workpaper/1","version":VERSION,"tax_year":2025,
            "client_id":request["client_id"],"revision_id":request["revision_id"],"input_digest":expected_digest,
            "sources":list(SOURCES),"standard":{"regular":usd(regular),"basic_after_dependent_limit":usd(basic),
            "additional_box_count":count,"additional":usd(extra),"standard_allowed":usd(std),
            "itemized_allowed":usd(itemized),"selected_method":method,"selected":usd(selected)},
            "schedule1a":{"line_candidates":lines,"vehicles":vehicles,"source_records":source_records,
            "part_applicability":{"II":bool(ea or eb or bt),"III":bool(ow or on),"IV":bool(vehicles),
            "V":bool(status!="mfs" and any(x["senior"] and x["ssn"] for x in owners.values()))}},
            "return_line_candidates":{"1040.12e":usd(selected),"1040.13b":usd(l["38"])},
            "income_before_qbi_unfloored":usd(agi-selected-l["38"]),
            "diagnostics":[{"code":"DEDUCTIONS.PARTIAL","severity":"error",
                "message":"Reviewed standard and Schedule 1-A arithmetic only; Schedule A, QBI, AGI, source eligibility and filing require separate workpapers."}],
            "can_finalize":False,"can_file":False,"can_efile":False}


def review_record(record):
    """Validate a reviewed standard-deduction/Schedule 1-A record."""
    if not isinstance(record, dict) or set(record) != {"request", "expected_digest"}:
        need(False, "Deductions review requires request and expected digest.")
    return calculate(record["request"], record["expected_digest"])
