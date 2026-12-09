"""Review-only dispatcher for the 2025 individual workpapers."""
from .individual_payroll import calculate_with_diagnostics as payroll, WorkpaperError
from .individual_deductions import calculate as deductions
from .individual_settlement import calculate_with_diagnostics as settlement
from .individual_schedule_a import calculate as schedule_a, calculate_with_deductions
from .optional_sales_tax import calculate as sales, calculate_with_schedule_a
from .individual_retirement import calculate as retirement
from .individual_income import calculate as income, calculate_with_deductions as income_with_deductions, verify_deduction_request

from .individual_regular_tax import calculate as regular_tax, compose as compose_tax
from .individual_credits import calculate as child_credits, bind_settlement as bind_child_credits
from .diagnostics import DiagnosticError, make

INCOME_KEYS=("income","retirement","retirement_prior","payroll")
TAX_KEYS=("income_chain","tax","qbi_prior")

SCHEMA="taxora/individual-workpaper-request/1"
TARGETS={"employment-tax":("payroll",),"deductions":("deductions",),
    "settlement":("current","inventory","payroll"),"schedule-a":("current","prior"),
    "itemized-and-standard":("current","prior","deductions"),"optional-sales-tax":("sales",),
    "sales-and-schedule-a":("sales","current","prior"),
    "sales-itemized-and-standard":("sales","current","prior","deductions"),
    "retirement":("retirement","retirement_prior"),"income":INCOME_KEYS,
    "income-and-deductions":(*INCOME_KEYS,"deductions"),
    "income-itemized-and-standard":(*INCOME_KEYS,"current","prior","deductions"),
    "income-sales-itemized-and-standard":(*INCOME_KEYS,"current","prior","deductions","sales"),
    "regular-tax":("tax","qbi_prior"),"income-regular-tax":TAX_KEYS,
    "income-tax-settlement":(*TAX_KEYS,"settlement_current","settlement_inventory"),
    "child-credits":("credits",),"child-credits-settlement":("credits","tax_settlement")}


class IndividualWorkpaperError(DiagnosticError, WorkpaperError):
    """Individual workpaper admission refusal with legacy compatibility."""


def _refused(line, message, fix):
    raise IndividualWorkpaperError(make("blocker", "Form 1040", line, message, fix))

def run(request):
    if type(request) is not dict or set(request)!={"schema","tax_year","workpaper","records","trusted"}:
        _refused("workpaper request", "Invalid individual-workpaper request", "Provide the complete reviewed workpaper request schema.")
    name=request["workpaper"];year=request["tax_year"]
    if request["schema"]!=SCHEMA or type(year) is not int or year!=2025 or type(name) is not str or name not in TARGETS:
        _refused("workpaper request", "Unsupported individual-workpaper target or year", "Select a supported 2025 individual workpaper target.")
    records=request["records"];trusted=request["trusted"];keys=set(TARGETS[name])
    if type(records) is not dict or set(records)!=keys or type(trusted) is not dict or set(trusted)!=keys:
        _refused("source inventory", "Unexpected individual-workpaper source inventory", "Provide exactly the reviewed sources required by the selected workpaper.")
    if name=="child-credits":
        out=child_credits(records["credits"],trusted["credits"])
    elif name=="child-credits-settlement":
        out=bind_child_credits(records["credits"],trusted["credits"],records["tax_settlement"],trusted["tax_settlement"])
    elif name=="regular-tax":
        out=regular_tax(records["tax"],records["qbi_prior"],trusted)
    elif name in ("income-regular-tax","income-tax-settlement"):
        out=compose_tax(records,trusted,settle=name=="income-tax-settlement")
    elif name=="retirement":
        out=retirement(records["retirement"],records["retirement_prior"],
            {"current":trusted["retirement"],"prior":trusted["retirement_prior"]})
    elif name=="income":
        out=income(*(records[k] for k in INCOME_KEYS),trusted)
    elif name=="income-and-deductions":
        out=income_with_deductions(*(records[k] for k in INCOME_KEYS),records["deductions"],trusted)
        std=records["deductions"]["standard"]
        if std["method"]!="standard" or std["mfs_spouse_itemizes"]:
            _refused("Schedule A", "Itemized election requires the actual Schedule A income-composition route.", "Use the itemized-and-standard composition route.")
    elif name in ("income-itemized-and-standard","income-sales-itemized-and-standard"):
        inc=income(*(records[k] for k in INCOME_KEYS),{k:trusted[k] for k in INCOME_KEYS})
        inner="sales-itemized-and-standard" if name=="income-sales-itemized-and-standard" else "itemized-and-standard"
        selected=run({"schema":SCHEMA,"tax_year":2025,"workpaper":inner,
                      "records":{k:records[k] for k in TARGETS[inner]},"trusted":{k:trusted[k] for k in TARGETS[inner]}})
        verify_deduction_request(inc,records["deductions"])
        if records["deductions"]["standard"]["method"]!="itemized":
            _refused("Schedule A", "This composition route requires an explicit itemized election.", "Set the reviewed deduction election to itemized.")
        if inner=="itemized-and-standard" and records["current"]["tax_election"]=="sales_table":
            _refused("Schedule A", "Use the composition route that binds the optional sales-tax worksheet.", "Use the sales-itemized-and-standard route.")
        out={**selected,"schema":"taxora/"+name+"-workpaper/1","income":inc,"input_digests":dict(trusted)}
    elif name=="employment-tax":out=payroll(records["payroll"],trusted["payroll"])
    elif name=="deductions":out=deductions(records["deductions"],trusted["deductions"])
    elif name=="settlement":out=settlement(records["current"],records["inventory"],records["payroll"],trusted)
    elif name=="schedule-a":out=schedule_a(records["current"],records["prior"],trusted)
    elif name=="itemized-and-standard":
        out=calculate_with_deductions(records["current"],records["prior"],records["deductions"],trusted)
    elif name=="optional-sales-tax":out=sales(records["sales"],trusted["sales"])
    elif name=="sales-and-schedule-a":
        out=calculate_with_schedule_a(records["sales"],records["current"],records["prior"],trusted)
    else:
        s=calculate_with_schedule_a(records["sales"],records["current"],records["prior"],
                                   {k:trusted[k] for k in ("sales","current","prior")})
        d=calculate_with_deductions(records["current"],records["prior"],records["deductions"],
                                   {k:trusted[k] for k in ("current","prior","deductions")})
        if s["schedule_a"]["line_candidates"]!=d["schedule_a"]["line_candidates"]:
            _refused("Schedule A", "Schedule A composition disagreement", "Reconcile the sales-tax and deduction workpapers before admission.")
        out={"schema":"taxora/sales-itemized-and-standard-workpaper/1","tax_year":2025,
             "input_digests":dict(trusted),"sales_tax":s["sales_tax"],"schedule_a":d["schedule_a"],
             "deductions":d["deductions"],"return_line_candidates":d["return_line_candidates"],
             "income_before_qbi_unfloored":d["income_before_qbi_unfloored"],
             "can_finalize":False,"can_file":False,"can_efile":False}
    if any(out.get(k) is not False for k in ("can_finalize","can_file","can_efile")):
        _refused("workpaper status", "Unexpected workpaper admission status", "Recompute the workpaper and verify all finalization gates are false.")
    return out

def review_record(record):
    """Validate and run a digest-bound individual workpaper request."""
    if not isinstance(record, dict) or set(record) != {"request", "source_digest"}:
        _refused("review record", "Individual workpaper review requires request and source_digest fields.",
                 "Provide exactly the reviewed workpaper request and its source digest.")
    request, expected = record["request"], record["source_digest"]
    if not isinstance(request, dict) or not isinstance(expected, str):
        _refused("review record", "Individual workpaper review record has invalid field types.",
                 "Provide a request object and a text source digest.")
    from .individual_payroll import digest
    if digest(request) != expected:
        _refused("review record", "Individual workpaper request digest mismatch.",
                 "Refresh the reviewed workpaper request digest before continuing.")
    return run(request)
