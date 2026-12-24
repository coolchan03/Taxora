"""Reviewed Form 1040 standard deduction and Schedule 1-A workpaper (2024, 2025 and 2026).

2025: standard deduction plus the 2025 Schedule 1-A deductions (tips, overtime,
car loan interest and the senior deduction).
2024: standard deduction only, from the 2024 Instructions for Form 1040 p. 34
and Rev. Proc. 2023-34 section 3.15. Schedule 1-A is a 2025-only form; any
2025-only entry on a 2024 request is refused.
2026: standard deduction from Rev. Proc. 2025-32 section 4.14 and Schedule 1-A
from the 2026 form face (f1040s1a--2026.pdf, pinned). The Form 1040 instructions
for 2026 are not posted, so eligibility judgments stay with the reviewer.

No eligibility inference from raw W-2s, VINs, identity numbers or job titles.
Only reviewed qualifying amounts enter; no automatic election, posting or filing.
Ordinary full-year resident cases, both spouses alive at year end where applicable.
"""
from datetime import date
from . import year_rules
from .individual_payroll import WorkpaperError, cents, usd, digest, guided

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

def need(ok, message):
    if not ok:
        raise guided("Form 1040", "Deduction inputs",
            message,
            "Correct the deduction request item this message names, then recompute.")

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

def age65(v, cutoff=date(1961,1,2), latest=date(2025,12,31)):
    need(type(v) is str and len(v)==10,"reviewed ISO birth date required")
    try:
        d=date.fromisoformat(v)
    except ValueError as e:
        raise guided("Form 1040", "Date of birth",
            "invalid birth date",
            "Enter the date of birth as a valid YYYY-MM-DD calendar date.") from e
    need(d.isoformat()==v and date(1900,1,1)<=d<=latest,"birth date outside supported scope")
    return d < cutoff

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

EMP_2026 = {"owner_id","source_document_id","qualified_w2_tp","qualified_4137_col_c","reviewed"}
BUS_2026 = {"owner_id","source_document_id","qualified_tips_1099","net_profit","allocable_deductions","reviewed"}

def _schedule_1a_2026(request, owners, status, joint, magi):
    """Schedule 1-A (Form 1040) 2026, lines 1-44, as printed on f1040s1a--2026.pdf."""
    source_records=[]
    def claimant(r, what):
        need(status!="mfs" and owners[r["owner_id"]]["ssn"], what+" claimant not eligible")
    emp=[]
    for r in rows(request["employee_tips"],EMP_2026,owners,5):
        claimant(r,"tip")
        w2=cash(r["qualified_w2_tp"]); form4137=cash(r["qualified_4137_col_c"])
        emp.append({"source_document_id":r["source_document_id"],"column_iii":usd(w2),
                    "column_iv":usd(form4137),"column_v":usd(max(w2,form4137))})
        source_records.append(("employee_tips",r["source_document_id"]))
    bus=[]
    for r in rows(request["business_tips"],BUS_2026,owners,5):
        claimant(r,"business tip")
        col_iii=cash(r["net_profit"],True); col_iv=cash(r["allocable_deductions"])
        col_xii=cash(r["qualified_tips_1099"]); col_v=col_iii-col_iv
        bus.append({"source_document_id":r["source_document_id"],"column_iii":usd(col_iii),
                    "column_iv":usd(col_iv),"column_v":usd(col_v),"column_xii":usd(col_xii),
                    "column_xiii":usd(max(0,min(col_v,col_xii)))})
        source_records.append(("business_tips",r["source_document_id"]))
    w2_ot=other_ot=0
    for r in rows(request["overtime"],OT,owners,100):
        claimant(r,"overtime")
        need(r["kind"] in ("w2","1099"),"unsupported overtime source")
        if r["kind"]=="w2": w2_ot+=cash(r["qualified_premium"])
        else: other_ot+=cash(r["qualified_premium"])
        source_records.append(("overtime",r["source_document_id"]))
    vehicles=[]; vins=set(); car_total=0
    for r in rows(request["vehicles"],CAR,owners,2):
        vehicle=ident(r["vehicle_id"])
        need(vehicle not in vins,"duplicate vehicle")
        vins.add(vehicle)
        paid=cash(r["qualified_interest"]); deducted=cash(r["deducted_elsewhere"])
        need(deducted<=paid,"interest already deducted exceeds qualified interest")
        car_total+=paid-deducted
        vehicles.append({"vehicle_id":vehicle,"source_document_id":r["source_document_id"],
                         "column_ii":usd(deducted),"column_iii":usd(paid-deducted)})
        source_records.append(("vehicle_interest",r["source_document_id"]))

    high = lambda single, mfj: mfj if joint else single
    l={"1":magi,"2a":0,"2b":0,"2c":0,"2d":0,"2e":0,"3":magi}
    l["5"]=sum(cents(x["column_v"]) for x in emp)
    l["7"]=sum(cents(x["column_xiii"]) for x in bus)
    l["8"]=l["5"]+l["7"]; l["9"]=min(2500000,l["8"])
    l["10"]=magi; l["11"]=high(15000000,30000000); l["12"]=max(0,magi-l["11"])
    tip_steps=l["12"]//100000                      # line 13 rounds down
    l["14"]=tip_steps*10000; l["15"]=max(0,l["9"]-l["14"])
    l["17"]=w2_ot; l["19"]=other_ot; l["20"]=w2_ot+other_ot
    l["21"]=min(high(1250000,2500000),l["20"])
    l["22"]=magi; l["23"]=high(15000000,30000000); l["24"]=max(0,magi-l["23"])
    ot_steps=l["24"]//100000                       # line 25 rounds down
    l["26"]=ot_steps*10000; l["27"]=max(0,l["21"]-l["26"])
    l["29"]=car_total; l["30"]=min(1000000,car_total)
    l["31"]=magi; l["32"]=high(10000000,20000000); l["33"]=max(0,magi-l["32"])
    car_steps=(l["33"]+99999)//100000              # line 34 rounds up
    l["35"]=car_steps*20000; l["36"]=max(0,l["30"]-l["35"])
    l["37"]=magi; l["38"]=high(7500000,15000000); l["39"]=max(0,magi-l["38"])
    l["40"]=(l["39"]*6+50)//100; l["41"]=max(0,600000-l["40"])
    l["42a"]=l["42b"]=0
    for x in owners.values():
        if status!="mfs" and x["senior"] and x["ssn"]:
            l["42a" if x["role"]=="taxpayer" else "42b"]=l["41"]
    l["43"]=l["42a"]+l["42b"]; l["44"]=l["15"]+l["27"]+l["36"]+l["43"]
    lines={k:usd(v) for k,v in l.items()}
    lines.update({"13":tip_steps,"25":ot_steps,"34":car_steps})
    return {"line_candidates":lines,"employee_tip_rows":emp,"business_tip_rows":bus,"vehicles":vehicles,
            "source_records":source_records,
            "part_applicability":{"II":bool(emp or bus),"III":bool(w2_ot or other_ot),"IV":bool(vehicles),
            "V":bool(l["43"] or (status!="mfs" and any(x["senior"] and x["ssn"] for x in owners.values())))}}

def calculate(request, expected_digest):
    obj(request,FIELDS)
    need(type(expected_digest) is str and digest(request)==expected_digest,"request digest mismatch")
    year=request["tax_year"]
    need(request["schema"]=="taxora/reviewed-1040-deductions/1" and type(year) is int
         and year in year_rules.SUPPORTED_YEARS,"only reviewed 2024, 2025 and 2026 requests supported")
    rules=year_rules.rules_for(year)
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
        owners[owner]={"role":role,"senior":age65(person["birth_date"],rules["age_blind_birth_before"],date(year,12,31)),
                       "blind":flag(person["blind_qualified"]),"dependent":flag(person["can_be_claimed"]),
                       "ssn":flag(person["valid_ssn"])}
    need("taxpayer" in roles,"taxpayer missing")
    s=request["standard"]
    # Optional line 12c: a dual-status alien's standard deduction is zero (2025 Form 1040 line 12c,
    # i1040 Exception 3; Pub. 519 chapter 6 also bars a joint return and head of household).
    need(type(s) is dict and STD<=set(s)<=STD|{"dual_status_alien"},"unexpected or missing workpaper fields")
    review(s["reviewed"])
    dual=flag(s.get("dual_status_alien",False))
    need(not (dual and status in ("mfj","hoh")),"a dual-status alien can't file jointly or as head of household")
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
    regular=int(rules["standard_deduction"][status]*100)
    floor=int(rules["dependent_floor"]*100)
    earned_add=int(rules["dependent_earned_add"]*100)
    basic=min(regular,max(floor,earned+earned_add)) if dependent else regular
    count=sum(int(x["senior"])+int(x["blind"]) for x in owners.values())+spouse_boxes
    extra=count*int(rules["additional_age_blind"][status]*100)
    std=0 if (spouse_item or dual) else basic+extra
    selected=std if method=="standard" else itemized

    if year == 2026:
        s1a=_schedule_1a_2026(request, owners, status, joint, magi)
        total=cents(s1a["line_candidates"]["44"])
        srcs=[year_rules.sources_for(2026)["rev_proc"],year_rules.sources_for(2026)["form_1040"],
              "https://www.irs.gov/pub/irs-pdf/f1040s1a.pdf"]
        return {"schema":"taxora/1040-deductions-workpaper/1","version":"2026.US.1040.deductions.2",
                "tax_year":year,"client_id":request["client_id"],"revision_id":request["revision_id"],
                "input_digest":expected_digest,"sources":srcs,
                "standard":{"regular":usd(regular),"basic_after_dependent_limit":usd(basic),
                "additional_box_count":count,"additional":usd(extra),"standard_allowed":usd(std),
                "itemized_allowed":usd(itemized),"selected_method":method,"selected":usd(selected)},
                "schedule1a":s1a,
                # "13b" is the data path's key for the Schedule 1-A total; the 2026 form prints it on line 13a.
                "return_line_candidates":{"1040.12e":usd(selected),"1040.13b":usd(total)},
                "income_before_qbi_unfloored":usd(agi-selected-total),
                "diagnostics":[{"code":"DEDUCTIONS.PARTIAL","severity":"error",
                    "message":"Reviewed standard and 2026 Schedule 1-A arithmetic only; the 2026 instructions are "
                              "not posted; Schedule A, QBI, AGI, source eligibility and filing require separate "
                              "workpapers."}],
                "can_finalize":False,"can_file":False,"can_efile":False}

    if year == 2024:
        if (request["employee_tips"] or request["business_tips"] or request["overtime"]
                or request["vehicles"]):
            raise guided("Schedule 1-A", "All parts",
                "Schedule 1-A did not exist for 2024; a 2024 return cannot use it.",
                "Remove the Schedule 1-A tips, overtime, car loan and senior entries from the 2024 request.")
        srcs=[year_rules.sources_for(2024)["instructions"],year_rules.sources_for(2024)["form_1040"]]
        return {"schema":"taxora/1040-deductions-workpaper/1","version":"2024.US.1040.deductions.1",
                "tax_year":year,"client_id":request["client_id"],"revision_id":request["revision_id"],
                "input_digest":expected_digest,"sources":srcs,
                "standard":{"regular":usd(regular),"basic_after_dependent_limit":usd(basic),
                "additional_box_count":count,"additional":usd(extra),"standard_allowed":usd(std),
                "itemized_allowed":usd(itemized),"selected_method":method,"selected":usd(selected)},
                "schedule1a":{"applicable":False,"line_candidates":{}},
                "return_line_candidates":{"1040.12e":usd(selected),"1040.13b":usd(0)},
                "income_before_qbi_unfloored":usd(agi-selected),
                "diagnostics":[{"code":"DEDUCTIONS.2024_STANDARD_ONLY","severity":"error",
                    "message":"2024 standard deduction only; Schedule 1-A is 2025-only and the 2024 Schedule A, QBI, AGI, source eligibility and filing require separate workpapers."}],
                "can_finalize":False,"can_file":False,"can_efile":False}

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
    return {"schema":"taxora/1040-deductions-workpaper/1","version":VERSION,"tax_year":year,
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
