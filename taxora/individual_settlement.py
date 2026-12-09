"""Reviewed ordinary 2025 Form 1040 tax/payment/settlement workpaper.

Use the existing employment-tax workpaper as the only payroll calculator.
Other taxes, credits, payment classification and penalty eligibility are
separately reviewed input, not inferred. Never writes a return or files it.
"""
from .individual_payroll import (calculate as calculate_payroll, cents, usd,
    digest, ident, reviewed, shape, WorkpaperError)
from .diagnostics import Diagnostic, DiagnosticError, make


class SettlementDiagnosticError(DiagnosticError, WorkpaperError):
    """Structured settlement refusal while preserving the legacy exception type."""


def calculate_with_diagnostics(current, inventory, payroll_request, trusted):
    """Run settlement and convert legacy refusals into a located blocker."""
    try:
        return calculate(current, inventory, payroll_request, trusted)
    except DiagnosticError:
        raise
    except WorkpaperError as exc:
        existing = getattr(exc, "diagnostic", None)
        if isinstance(existing, Diagnostic):
            raise SettlementDiagnosticError(make(
                "blocker", "Form 1040",
                "settlement" if existing.line == "input" else existing.line,
                existing.message,
                existing.fix if not existing.fix.startswith("Review the cited workpaper")
                else "Correct the reviewed settlement source, payroll reconciliation, or payment controls, then recalculate.",
                existing.target
            )) from exc
        raise SettlementDiagnosticError(make(
            "blocker", "Form 1040", "settlement", str(exc),
            "Correct the reviewed settlement source, payroll reconciliation, or payment controls, then recalculate."
        )) from exc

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
        raise WorkpaperError("Reviewed settlement source digest mismatch.")
    if data["schema"]!=schema or type(data["tax_year"]) is not int or data["tax_year"]!=2025:
        raise WorkpaperError("Unsupported settlement year or receipt schema.")
    for key in IDS: ident(data[key])
    reviewed(data["scope_reviewed"])


def calculate(current,inventory,payroll_request,trusted):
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
        raise WorkpaperError("Settlement client or revision mismatch.")
    status=current["filing_status"]
    if type(status) is not str or status not in STATUSES:
        raise WorkpaperError("Unsupported filing status.")
    payroll=calculate_payroll(payroll_request,trusted["payroll"])
    if any(current[k]!=payroll_request[k] for k in ("client_id","revision_id","filing_status")):
        raise WorkpaperError("Payroll and settlement client/revision/status mismatch.")
    if any(d["code"]!="EMPLOYMENT.PARTIAL" for d in payroll["diagnostics"]):
        raise WorkpaperError("Unresolved employer-specific payroll correction.")
    control=current["line_controls"];shape(control,CONTROLS)
    independent={k:cents(control[k]) for k in CONTROLS}
    rows=inventory["items"]
    if type(rows) is not list or len(rows)>5000:
        raise WorkpaperError("Explicit bounded reviewed source inventory required.")
    amounts=dict.fromkeys(CATEGORIES,0);ids=set();pairs=set();trace={}
    for row in rows:
        shape(row,ITEM);item=ident(row["item_id"]);doc=ident(row["source_document_id"])
        reviewed(row["reviewed"]);cat=row["category"]
        if type(cat) is not str or cat not in amounts:
            raise WorkpaperError("Unknown or payroll-reserved settlement category.")
        if item in ids or (doc,cat) in pairs:
            raise WorkpaperError("Duplicate settlement item or document/category.")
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
        raise WorkpaperError("Independent 1040 totals differ from reviewed source and payroll arithmetic.")
    penalty=current["penalty"];shape(penalty,PENALTY);reviewed(penalty["reviewed"])
    ident(penalty["source_document_id"]);mode=penalty["mode"]
    if mode=="irs_calculates":
        if penalty["amount"] is not None:
            raise WorkpaperError("IRS-calculates mode must not specify a penalty.")
        p=0;line38=None
    elif mode in ("reviewed_calculation","reviewed_no_penalty"):
        p=cents(penalty["amount"])
        if mode=="reviewed_no_penalty" and p:
            raise WorkpaperError("No-penalty decision requires zero.")
        line38=usd(p) if mode=="reviewed_calculation" else None
    else:raise WorkpaperError("Explicit reviewed penalty treatment required.")
    allocation=current["refund_allocation"];shape(allocation,ALLOCATION)
    reviewed(allocation["reviewed"]);applied=cents(allocation["apply_to_next_year"])
    over=max(0,l["33"]-l["24"]);net=max(0,over-p)
    if mode=="irs_calculates" and applied:
        raise WorkpaperError("Review allocation after uncertain IRS penalty; no automatic credit election.")
    if applied>net:raise WorkpaperError("Requested application exceeds available overpayment after penalty.")
    l.update({"34":over,"35a":net-applied,"36":applied,"37":max(0,l["24"]+p-l["33"])})
    if l["35a"]+l["36"]+min(p,over)!=over or l["37"]!=max(0,l["24"]-l["33"])+max(0,p-over):
        raise WorkpaperError("Settlement conservation failure.")
    candidates={k:usd(v) for k,v in l.items()};candidates["38"]=line38
    return {"schema":"taxora/1040-settlement-workpaper/1","version":VERSION,"tax_year":2025,
        "client_id":current["client_id"],"revision_id":current["revision_id"],"filing_status":status,
        "line_candidates":candidates,"sources":dict(SOURCES),"trusted_receipts":dict(trusted),
        "employment_tax":payroll["return_line_candidates"],"source_item_ids_by_category":{k:sorted(v) for k,v in trace.items()},
        "tax_balance_before_penalty":usd(max(0,l["24"]-l["33"])),
        "penalty_absorbed_by_overpayment":usd(min(p,over)),
        "penalty_mode":mode,"irs_penalty_unresolved":mode=="irs_calculates",
        "diagnostics":[{"code":"SETTLEMENT.PARTIAL","severity":"error","message":"Reviewed page 2 calculation only; verify complete return, refund allocation, penalties and filing."}],
        "can_finalize":False,"can_file":False,"can_efile":False}

def review_record(record):
    """Validate and calculate a reviewed settlement record."""
    if not isinstance(record, dict) or set(record) != {"current", "inventory", "payroll", "trusted"}:
        raise SettlementDiagnosticError(make("blocker", "Form 1040", "settlement review",
            "Reviewed settlement requires current, inventory, payroll and trusted fields.",
            "Provide exactly the reviewed settlement records and source digests."))
    current, inventory = record["current"], record["inventory"]
    payroll, trusted = record["payroll"], record["trusted"]
    if not all(isinstance(v, dict) for v in (current, inventory, payroll, trusted)):
        raise SettlementDiagnosticError(make("blocker", "Form 1040", "settlement review",
            "Settlement review record has invalid field types.",
            "Provide object values for current, inventory, payroll and trusted inputs."))
    try:
        return calculate(current, inventory, payroll, trusted)
    except DiagnosticError:
        raise
    except WorkpaperError as exc:
        raise SettlementDiagnosticError(make("blocker", "Form 1040", "settlement", str(exc),
            "Correct the reviewed settlement source, payroll reconciliation, or payment controls, then recalculate.")) from exc
