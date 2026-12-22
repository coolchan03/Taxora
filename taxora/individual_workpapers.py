"""Review-only dispatcher for the 2025 individual workpapers."""
from .individual_payroll import calculate as payroll, WorkpaperError, guided
from .individual_deductions import calculate as deductions
from .individual_settlement import calculate as settlement
from .individual_schedule_a import calculate as schedule_a, calculate_with_deductions
from .optional_sales_tax import calculate as sales, calculate_with_schedule_a
from .individual_retirement import calculate as retirement
from .individual_income import calculate as income, calculate_with_deductions as income_with_deductions, verify_deduction_request

from .individual_regular_tax import calculate as regular_tax, compose as compose_tax
from .individual_credits import calculate as child_credits, bind_settlement as bind_child_credits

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
    "settlement-with-schedules":("current","inventory","payroll","schedule_c","schedule_se"),
    "child-credits":("credits",),"child-credits-settlement":("credits","tax_settlement")}

def run(request):
    if type(request) is not dict or set(request)!={"schema","tax_year","workpaper","records","trusted"}:
        raise guided("Form 1040", "Request",
            "Invalid individual-workpaper request",
            "Send exactly schema, tax_year, workpaper, records and trusted.")
    name=request["workpaper"];year=request["tax_year"]
    if request["schema"]!=SCHEMA or type(year) is not int or year!=2025 or type(name) is not str or name not in TARGETS:
        raise guided("Form 1040", "Workpaper target",
            "Unsupported individual-workpaper target or year",
            "Use the workpaper request schema, tax_year 2025 and a listed workpaper name.")
    records=request["records"];trusted=request["trusted"];keys=set(TARGETS[name])
    if type(records) is not dict or set(records)!=keys or type(trusted) is not dict or set(trusted)!=keys:
        raise guided("Form 1040", "Source inventory",
            "Unexpected individual-workpaper source inventory",
            "Supply records and trusted with exactly the keys this workpaper target lists.")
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
            raise guided("Schedule A", "Election",
                "Itemized election requires the actual Schedule A income-composition route.",
                "Use the Schedule A income-composition route when itemizing.")
    elif name in ("income-itemized-and-standard","income-sales-itemized-and-standard"):
        inc=income(*(records[k] for k in INCOME_KEYS),{k:trusted[k] for k in INCOME_KEYS})
        inner="sales-itemized-and-standard" if name=="income-sales-itemized-and-standard" else "itemized-and-standard"
        selected=run({"schema":SCHEMA,"tax_year":2025,"workpaper":inner,
                      "records":{k:records[k] for k in TARGETS[inner]},"trusted":{k:trusted[k] for k in TARGETS[inner]}})
        verify_deduction_request(inc,records["deductions"])
        if records["deductions"]["standard"]["method"]!="itemized":
            raise guided("Schedule A", "Election",
                "This composition route requires an explicit itemized election.",
                "Set the deductions method to itemized, or use the standard deduction route.")
        if inner=="itemized-and-standard" and records["current"]["tax_election"]=="sales_table":
            raise guided("Schedule A", "Line 5a",
                "Use the composition route that binds the optional sales-tax worksheet.",
                "Use the composition route that includes the optional sales tax worksheet.")
        out={**selected,"schema":"taxora/"+name+"-workpaper/1","income":inc,"input_digests":dict(trusted)}
    elif name=="settlement-with-schedules":
        from .individual_payroll import digest
        for k in ("schedule_c","schedule_se"):
            if type(trusted[k]) is not str or digest(records[k])!=trusted[k]:
                raise guided("Form 1040", "Schedule digests",
                    "Schedule result digest mismatch.",
                    "Recompute the trusted digests from the schedule_c and schedule_se records.")
        se=records["schedule_se"]
        if type(se) is not dict or set(se)!={"owner_id","result"}:
            raise guided("Schedule SE", "Record",
                "schedule_se record must be {owner_id, result}.",
                "Supply schedule_se as an object with owner_id and result only.")
        out=settlement(records["current"],records["inventory"],records["payroll"],
                       {k:trusted[k] for k in ("current","inventory","payroll")},
                       schedule_c=records["schedule_c"],schedule_se=se["result"],se_owner=se["owner_id"])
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
            raise guided("Schedule A", "Composition",
                "Schedule A composition disagreement",
                "Rebuild both records from the same current, prior and deductions sources.")
        out={"schema":"taxora/sales-itemized-and-standard-workpaper/1","tax_year":2025,
             "input_digests":dict(trusted),"sales_tax":s["sales_tax"],"schedule_a":d["schedule_a"],
             "deductions":d["deductions"],"return_line_candidates":d["return_line_candidates"],
             "income_before_qbi_unfloored":d["income_before_qbi_unfloored"],
             "can_finalize":False,"can_file":False,"can_efile":False}
    if any(out.get(k) is not False for k in ("can_finalize","can_file","can_efile")):
        raise guided("Form 1040", "Admission status",
            "Unexpected workpaper admission status",
            "Do not alter the output flags; report this result and rerun from unmodified sources.")
    return out
