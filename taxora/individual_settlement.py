"""Reviewed ordinary 2025 Form 1040 tax/payment/settlement workpaper.

Use the existing employment-tax workpaper as the only payroll calculator.
Other taxes, credits, payment classification and penalty eligibility are
separately reviewed input, not inferred. Never writes a return or files it.
"""
from .individual_payroll import (calculate as calculate_payroll, cents, usd,
    digest, ident, reviewed, shape, WorkpaperError, guided)

VERSION="2025.US.1040.settlement.1"
SOURCES={"form":"https://www.irs.gov/pub/irs-prior/f1040--2025.pdf",
    "instructions":"https://www.irs.gov/instructions/i1040gi"}
STATUSES={"single","mfj","mfs","hoh","qss"}
IDS=("client_id","revision_id","source_document_id")
ROOT=("schema","tax_year",*IDS,"filing_status","scope_reviewed","line_controls",
      "penalty","refund_allocation")
INVENTORY=("schema","tax_year",*IDS,"scope_reviewed","items")
ITEM=("item_id","source_document_id","category","amount","reviewed")
CATEGORIES=("16","17","19","20","23_other","25a","25b","25c_other",
    "26_estimated","26_prior_overpayment","27a","28","29","30","31_other")
CONTROLS=("16","17","19","20","23","24","25a","25b","25c","25d","26",
    "27a","28","29","30","31","32","33")
PENALTY=("mode","amount","source_document_id","reviewed")
ALLOCATION=("apply_to_next_year","reviewed")


def _receipt(data,fields,schema,expected):
    shape(data,fields)
    if type(expected) is not str or digest(data)!=expected:
        raise guided("Form 1040", "Source digest",
            "Reviewed settlement source digest mismatch.",
            "Recompute the digest from the reviewed source, or restore the source that matches the trusted digest.")
    if data["schema"]!=schema or type(data["tax_year"]) is not int or data["tax_year"]!=2025:
        raise guided("Form 1040", "Schema and tax year",
            "Unsupported settlement year or receipt schema.",
            "Use the matching settlement receipt schema with tax_year 2025.")
    for key in IDS: ident(data[key])
    reviewed(data["scope_reviewed"])


def _joined_schedules(schedule_c,schedule_se,se_owner):
    """Schedule C line 31 -> Schedule SE line 2 -> Schedule 2 line 4 and Schedule 1 lines 3 and 15.

    Mirrors taxora/form1040_from_data.py: the Schedule SE result supplies Schedule 2 line 4
    (line 12) and Schedule 1 line 15 (line 13); Schedule C line 31 is Schedule 1 line 3. The
    payroll workpaper then takes that SE tax (and Form 8959 SE income) from the result, and
    its own self-employment activity rows for the same person are refused.
    """
    if schedule_c is None and schedule_se is None and se_owner is None: return None,{}
    if schedule_se is None or se_owner is None: raise guided("Form 1040", "Schedule C and SE inputs",
                                                    "Schedule C and Schedule SE must be supplied together with their owner.",
                                                    "Pass schedule_c together with schedule_se and se_owner, or omit all three.")
    if type(schedule_se) is not dict or schedule_se.get("form")!="Schedule SE":
        raise guided("Schedule SE", "Input",
            "Schedule SE input must be the result of taxora.schedule_se.schedule_se.",
            "Pass the result returned by taxora.schedule_se.schedule_se.")
    ident(se_owner)
    if schedule_c is not None:
        if type(schedule_c) is not dict or "line31" not in schedule_c:
            raise guided("Schedule C", "Input",
                "Schedule C input must be the result of taxora.schedule_c.schedule_c.",
                "Pass the result returned by taxora.schedule_c.schedule_c.")
        if schedule_c.get("tax_year",2025)!=2025: raise guided("Schedule C", "Tax year",
                                                      "Schedule C join is 2025 only.",
                                                      "Use a 2025 Schedule C result.")
        c31=cents(schedule_c["line31"],True)
        if cents(schedule_se["lines"]["3"],True)!=c31:
            raise guided("Schedule SE", "Line 2",
                "Schedule SE line 2 must equal Schedule C line 31.",
                "Rebuild Schedule SE with line 2 equal to Schedule C line 31.")
    sch1={"3":usd(c31)} if schedule_c is not None else {}
    sch1["15"]=schedule_se["lines"]["13"]
    return {str(se_owner):schedule_se},{"schedule1":sch1,"schedule2":{"4":schedule_se["lines"]["12"]},
        "schedule_c_line31":schedule_c["line31"] if schedule_c is not None else None,
        "schedule_se_form_digest":digest(schedule_se)}

def calculate(current,inventory,payroll_request,trusted,schedule_c=None,schedule_se=None,se_owner=None):
    """2025 page 2 line arithmetic, payroll reconciliation and refund allocation.

    Scope: reviewed domestic resident-individual ordinary return; tax, AMT,
    nonrefundable and refundable credits, other taxes, withholding and payments
    independently determined. No injured spouse, offsets, joint payment splits,
    section 965, separate payment credits, or late-file/pay penalties. No
    inferred credits, automatic refund election, or bank account data. The
    Form 2210 amount is separately reviewed; IRS-computes mode is explicit.
    """
    shape(trusted,("current","inventory","payroll"))
    _receipt(current,ROOT,"taxora/reviewed-1040-settlement/1",trusted["current"])
    _receipt(inventory,INVENTORY,"taxora/reviewed-1040-settlement-inventory/1",trusted["inventory"])
    if any(current[k]!=inventory[k] for k in ("client_id","revision_id")):
        raise guided("Form 1040", "Settlement identity",
            "Settlement client or revision mismatch.",
            "Use the same client_id and revision_id in the current and inventory records.")
    status=current["filing_status"]
    if type(status) is not str or status not in STATUSES:
        raise guided("Form 1040", "Filing status",
            "Unsupported filing status.",
            "Enter a supported reviewed filing status in filing_status.")
    se_results,joined=_joined_schedules(schedule_c,schedule_se,se_owner)
    payroll=calculate_payroll(payroll_request,trusted["payroll"],se_results)
    if any(current[k]!=payroll_request[k] for k in ("client_id","revision_id","filing_status")):
        raise guided("Form 1040", "Payroll identity",
            "Payroll and settlement client/revision/status mismatch.",
            "Rebuild the payroll request with this client, revision and filing status.")
    if any(d["code"]!="EMPLOYMENT.PARTIAL" for d in payroll["diagnostics"]):
        raise guided("Form 1040", "Payroll diagnostics",
            "Unresolved employer-specific payroll correction.",
            "Resolve the payroll diagnostics other than EMPLOYMENT.PARTIAL before settlement.")
    control=current["line_controls"];shape(control,CONTROLS)
    independent={k:cents(control[k]) for k in CONTROLS}
    rows=inventory["items"]
    if type(rows) is not list or len(rows)>5000:
        raise guided("Form 1040", "Settlement inventory",
            "Explicit bounded reviewed source inventory required.",
            "Supply the inventory items as a list of at most 5000 rows.")
    amounts=dict.fromkeys(CATEGORIES,0);ids=set();pairs=set();trace={}
    for row in rows:
        shape(row,ITEM);item=ident(row["item_id"]);doc=ident(row["source_document_id"])
        reviewed(row["reviewed"]);cat=row["category"]
        if type(cat) is not str or cat not in amounts:
            raise guided("Form 1040", "Settlement category",
                "Unknown or payroll-reserved settlement category.",
                "Use a listed settlement category; payroll amounts belong in the payroll request.")
        if item in ids or (doc,cat) in pairs:
            raise guided("Form 1040", "Settlement items",
                "Duplicate settlement item or document/category.",
                "Use a unique item id and one row per document and category.")
        ids.add(item);pairs.add((doc,cat));amounts[cat]+=cents(row["amount"])
        trace.setdefault(cat,[]).append(item)
    pay=payroll["return_line_candidates"]
    payroll_tax=cents(pay["schedule2.4"])+cents(pay["schedule2.11"])
    addmed_withheld=cents(pay["1040.25c.additional_medicare_component"])
    excess=cents(pay["schedule3.11"])
    # Only explicit nonpayroll components arrive in the separate ledger.
    # The independent full line controls must match after payroll is composed.
    l={k:amounts[k] for k in ("16","17","19","20","25a","25b","27a","28","29","30")}
    l["18"]=l["16"]+l["17"];l["21"]=l["19"]+l["20"]
    l["22"]=max(0,l["18"]-l["21"])
    l["23"]=amounts["23_other"]+payroll_tax;l["24"]=l["22"]+l["23"]
    l["25c"]=amounts["25c_other"]+addmed_withheld
    l["25d"]=l["25a"]+l["25b"]+l["25c"]
    l["26"]=amounts["26_estimated"]+amounts["26_prior_overpayment"]
    l["31"]=amounts["31_other"]+excess
    l["32"]=sum(l[k] for k in ("27a","28","29","30","31"))
    l["33"]=l["25d"]+l["26"]+l["32"]
    if any(l[k]!=independent[k] for k in CONTROLS):
        raise guided("Form 1040", "Lines 24 to 33",
            "Independent 1040 totals differ from reviewed source and payroll arithmetic.",
            "Make the independent control totals equal the totals from the reviewed sources and payroll.")
    penalty=current["penalty"];shape(penalty,PENALTY);reviewed(penalty["reviewed"])
    ident(penalty["source_document_id"]);mode=penalty["mode"]
    if mode=="irs_calculates":
        if penalty["amount"] is not None:
            raise guided("Form 1040", "Line 38",
                "IRS-calculates mode must not specify a penalty.",
                "Set the penalty amount to null when the IRS is to calculate it.")
        p=0;line38=None
    elif mode in ("reviewed_calculation","reviewed_no_penalty"):
        p=cents(penalty["amount"])
        if mode=="reviewed_no_penalty" and p:
            raise guided("Form 1040", "Line 38",
                "No-penalty decision requires zero.",
                "Enter a zero penalty amount, or choose reviewed_calculation.")
        line38=usd(p) if mode=="reviewed_calculation" else None
    else:raise guided("Form 1040", "Line 38",
             "Explicit reviewed penalty treatment required.",
             "Choose irs_calculates, reviewed_no_penalty or reviewed_calculation as the penalty mode.")
    allocation=current["refund_allocation"];shape(allocation,ALLOCATION)
    reviewed(allocation["reviewed"]);applied=cents(allocation["apply_to_next_year"])
    over=max(0,l["33"]-l["24"]);net=max(0,over-p)
    if mode=="irs_calculates" and applied:
        raise guided("Form 1040", "Line 36",
            "Review allocation after uncertain IRS penalty; no automatic credit election.",
            "Request no amount applied to next year while the IRS calculates the penalty.")
    if applied>net:raise guided("Form 1040", "Line 36",
                       "Requested application exceeds available overpayment after penalty.",
                       "Lower the amount applied to next year to no more than the overpayment after the penalty.")
    l.update({"34":over,"35a":net-applied,"36":applied,"37":max(0,l["24"]+p-l["33"])})
    if l["35a"]+l["36"]+min(p,over)!=over or l["37"]!=max(0,l["24"]-l["33"])+max(0,p-over):
        raise guided("Form 1040", "Lines 34 to 37",
            "Settlement conservation failure.",
            "Check the payment, penalty and application amounts so refund, applied and balance due foot.")
    candidates={k:usd(v) for k,v in l.items()};candidates["38"]=line38
    return {"schema":"taxora/1040-settlement-workpaper/1","version":VERSION,"tax_year":2025,
        "client_id":current["client_id"],"revision_id":current["revision_id"],"filing_status":status,
        "line_candidates":candidates,"sources":dict(SOURCES),"trusted_receipts":dict(trusted),
        "employment_tax":payroll["return_line_candidates"],"source_item_ids_by_category":{k:sorted(v) for k,v in trace.items()},
        "tax_balance_before_penalty":usd(max(0,l["24"]-l["33"])),
        "penalty_absorbed_by_overpayment":usd(min(p,over)),
        "penalty_mode":mode,"irs_penalty_unresolved":mode=="irs_calculates",
        "joined_schedules":joined or None,
        "diagnostics":[{"code":"SETTLEMENT.PARTIAL","severity":"error","message":"Reviewed page 2 calculation only; verify complete return, refund allocation, penalties and filing."}],
        "can_finalize":False,"can_file":False,"can_efile":False}
