"""Draft text rendering for the reviewed Form 990-EZ core."""

from decimal import Decimal

from taxora.diagnostics import DiagnosticError, make
from taxora.form990ez import check_eligibility


class Form990EZPrintError(DiagnosticError):
    """Structured refusal for incomplete Form 990-EZ draft output."""


CAPTIONS = {
    "total_revenue": ("9", "Total revenue"),
    "total_expenses": ("17", "Total expenses"),
    "excess_or_deficit": ("18", "Excess or (deficit) for the year"),
    "beginning_net_assets": ("19", "Net assets or fund balances, beginning"),
    "other_changes": ("20", "Other changes in net assets or fund balances"),
    "ending_net_assets": ("21", "Net assets or fund balances, end"),
}
BASE_REVENUE_CAPTIONS = {
    "contributions": ("1", "Contributions, gifts, grants, and similar amounts received"),
    "program_service": ("2", "Program service revenue"),
    "membership": ("3", "Membership dues and assessments"),
    "investment": ("4", "Investment income"),
    "other_revenue": ("8", "Other revenue"),
}
BALANCE_CAPTIONS = {
    "cash": (22, "Cash, savings, and investments"),
    "land_buildings_equipment": (23, "Land and buildings"),
    "other_assets": (24, "Other assets"),
    "total_assets": (25, "Total assets"),
    "liabilities": (26, "Total liabilities"),
    "net_assets": (27, "Net assets or fund balances"),
}
REVENUE_DETAIL_CAPTIONS = {
    "5a": "Gross asset-sale proceeds",
    "5b": "Asset basis and sale expenses",
    "5c": "Gain or (loss) on asset sales",
    "6a": "Gross gaming income",
    "6b": "Gross fundraising income",
    "6c": "Direct event expenses",
    "6d": "Net gaming and fundraising income",
    "7a": "Gross inventory sales",
    "7b": "Cost of goods sold",
    "7c": "Gross profit or (loss) on inventory",
}
EXPENSE_LINE_CAPTIONS = {
    "10": "Grants and similar amounts paid",
    "11": "Benefits paid to or for members",
    "12": "Salaries, other compensation, and employee benefits",
    "13": "Professional fees and other payments to contractors",
    "14": "Occupancy, rent, utilities, and maintenance",
    "15": "Printing, publications, postage, and shipping",
    "16": "Other expenses",
}


def _refused(line, message, fix):
    raise Form990EZPrintError(make("blocker", "Form 990-EZ", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, "Form 990-EZ draft result is missing an amount.",
                 "Recalculate the reviewed Form 990-EZ core before printing.")
    try:
        return f"{Decimal(value):,.2f}"
    except Exception:
        _refused(line, "Form 990-EZ draft result contains an invalid amount.",
                 "Recalculate the reviewed Form 990-EZ core before printing.")


def render(result, *, fileable=False):
    if not isinstance(result, dict):
        _refused("result", "A reviewed Form 990-EZ result is required.",
                 "Provide the result from the reviewed Form 990-EZ calculation.")
    for key in CAPTIONS:
        if key not in result:
            _refused(key, "Reviewed Form 990-EZ result is incomplete.",
                     "Recalculate the reviewed Form 990-EZ core before printing.")
    try:
        expected_ending = (Decimal(result["beginning_net_assets"])
                           + Decimal(result["excess_or_deficit"])
                           + Decimal(result["other_changes"]))
        actual_ending = Decimal(result["ending_net_assets"])
    except Exception:
        _refused("21", "Reviewed Form 990-EZ net-asset roll-forward contains an invalid amount.",
                 "Recalculate the reviewed Form 990-EZ net-asset roll-forward before printing.")
    if expected_ending != actual_ending:
        _refused("21", "Form 990-EZ ending net assets do not reconcile to the reviewed roll-forward.",
                 "Reconcile lines 18, 19, 20, and 21 before printing the Form 990-EZ draft.")
    out = [] if fileable else ["DRAFT - NOT FOR FILING. Reviewed Form 990-EZ summary."]
    out += ["Form 990-EZ (2025)", "-" * 78, "Part I and Part II"]
    revenue = result.get("revenue")
    if revenue is not None:
        if not isinstance(revenue, dict) or set(revenue) != set(BASE_REVENUE_CAPTIONS):
            _refused("revenue", "Reviewed Form 990-EZ revenue lines are incomplete.",
                     "Recalculate Part I lines 1-4 and 8 from reviewed revenue inputs.")
        try:
            base_revenue = sum((Decimal(str(value)) for value in revenue.values()),
                               Decimal("0.00"))
            reported_revenue = Decimal(result["total_revenue"])
        except Exception:
            _refused("9", "Reviewed Form 990-EZ line 9 or revenue amounts are invalid.",
                     "Recalculate Part I revenue lines before printing.")
        if "revenue_details" not in result and base_revenue != reported_revenue:
            _refused("9", "Form 990-EZ line 9 does not reconcile to revenue lines 1-4 and 8.",
                     "Reconcile the reported revenue total to the reviewed Part I line amounts.")
        for key in ("contributions", "program_service", "membership", "investment"):
            line, caption = BASE_REVENUE_CAPTIONS[key]
            out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, revenue[key]):>16}")
    if "revenue_details" in result:
        details = result["revenue_details"]
        if not isinstance(details, dict) or set(details) != set(REVENUE_DETAIL_CAPTIONS):
            _refused("revenue details", "Reviewed Form 990-EZ additional revenue lines are incomplete.",
                     "Recalculate lines 5a-7c from the reviewed revenue inputs.")
        try:
            amounts = {line: Decimal(details[line]) for line in REVENUE_DETAIL_CAPTIONS}
            base_revenue = sum((Decimal(value) for value in result["revenue"].values()),
                               Decimal("0.00"))
            reported_revenue = Decimal(result["total_revenue"])
        except Exception:
            _refused("revenue details", "Reviewed Form 990-EZ revenue amounts are invalid.",
                     "Recalculate lines 5a-7c from the reviewed revenue inputs.")
        if (amounts["5c"] != amounts["5a"] - amounts["5b"]
                or amounts["6d"] != amounts["6a"] + amounts["6b"] - amounts["6c"]
                or amounts["7c"] != amounts["7a"] - amounts["7b"]
                or reported_revenue != base_revenue + amounts["5c"] + amounts["6d"] + amounts["7c"]):
            _refused("revenue details", "Form 990-EZ additional revenue lines do not reconcile to line 9.",
                     "Reconcile lines 5c, 6d, and 7c to total revenue on line 9.")
        for line, caption in REVENUE_DETAIL_CAPTIONS.items():
            out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, amounts[line]):>16}")
    if revenue is not None:
        line, caption = BASE_REVENUE_CAPTIONS["other_revenue"]
        out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, revenue['other_revenue']):>16}")
    line, caption = CAPTIONS["total_revenue"]
    out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, result['total_revenue']):>16}")
    if "expense_lines" in result:
        expense_lines = result["expense_lines"]
        if not isinstance(expense_lines, dict) or set(expense_lines) != set(EXPENSE_LINE_CAPTIONS):
            _refused("expenses", "Reviewed Form 990-EZ expense lines are incomplete.",
                     "Recalculate Part I lines 10-16 from detailed expense inputs.")
        try:
            line_expenses = {line: Decimal(expense_lines[line]) for line in EXPENSE_LINE_CAPTIONS}
            total_expenses = Decimal(result["total_expenses"])
        except Exception:
            _refused("expenses", "Reviewed Form 990-EZ expense amounts are invalid.",
                     "Recalculate Part I lines 10-17 from reviewed expense inputs.")
        if any(amount < 0 for amount in line_expenses.values()) or sum(
                line_expenses.values(), Decimal("0.00")) != total_expenses:
            _refused("17", "Form 990-EZ expense lines do not reconcile to line 17.",
                     "Reconcile lines 10-16 to total expenses on line 17.")
        for line, caption in EXPENSE_LINE_CAPTIONS.items():
            out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, line_expenses[line]):>16}")
    for key, (line, caption) in CAPTIONS.items():
        if key == "total_revenue":
            continue
        out.append(f"  Line {line:>2}  {caption:<46} {_amount(line, result[key]):>16}")
    if "eligibility" in result:
        eligibility = result["eligibility"]
        if not isinstance(eligibility, dict) or set(eligibility) != {
                "gross_receipts", "total_assets", "eligible_for_990ez", "recommended_form"}:
            _refused("eligibility", "Reviewed Form 990-EZ eligibility result is incomplete.",
                     "Recalculate the gross-receipts and total-assets threshold review.")
        expected_eligibility = check_eligibility(
            gross_receipts=str(eligibility["gross_receipts"]),
            total_assets=str(eligibility["total_assets"]),
        )
        if any(eligibility[key] != expected_eligibility[key]
               for key in expected_eligibility):
            _refused("eligibility", "Form 990-EZ eligibility result does not match its reviewed amounts.",
                     "Recalculate the gross-receipts and total-assets threshold review.")
        out.append(f"Recommended return: Form {eligibility['recommended_form']}")
    if "balance_sheet" in result:
        balance = result["balance_sheet"]
        if not isinstance(balance, dict):
            _refused("balance sheet", "Form 990-EZ balance-sheet print data must be a mapping.",
                     "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
        try:
            balance_values = balance.get("end", balance)
            balance_net_assets = Decimal(balance_values["net_assets"])
            ending_net_assets = Decimal(result["ending_net_assets"])
        except Exception:
            _refused("balance sheet line 27", "Reviewed Form 990-EZ balance-sheet net assets are invalid.",
                     "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
        if balance_net_assets != ending_net_assets:
            _refused("balance sheet line 27",
                     "Form 990-EZ balance-sheet net assets do not agree with line 21.",
                     "Reconcile Part II line 27, column (B), to Part I line 21 before printing.")
        out.append("Part II balance sheet")
        if "beginning" in balance and "end" in balance:
            for period in ("beginning", "end"):
                values = balance[period]
                if not isinstance(values, dict):
                    _refused(f"balance sheet {period}", "Form 990-EZ balance-sheet period must be a mapping.",
                             "Recalculate the reviewed Form 990-EZ beginning and ending balance sheets.")
                try:
                    total_assets = sum((Decimal(values[key]) for key in
                                        ("cash", "land_buildings_equipment", "other_assets")),
                                       Decimal("0.00"))
                    stated_assets = Decimal(values["total_assets"])
                    liabilities_and_net_assets = (Decimal(values["liabilities"])
                                                  + Decimal(values["net_assets"]))
                except Exception:
                    _refused(f"balance sheet {period}", "Form 990-EZ balance-sheet amounts are invalid.",
                             "Recalculate the reviewed Form 990-EZ beginning and ending balance sheets.")
                if total_assets != stated_assets or liabilities_and_net_assets != stated_assets:
                    _refused(f"balance sheet {period}", "Form 990-EZ balance-sheet totals do not reconcile.",
                             "Reconcile Part II lines 22-27 for each period before printing.")
            try:
                beginning_net_assets = Decimal(balance["beginning"]["net_assets"])
                line_19_net_assets = Decimal(result["beginning_net_assets"])
            except Exception:
                _refused("balance sheet line 27 beginning", "Beginning net assets are invalid.",
                         "Recalculate Part II line 27, column (A), and Part I line 19.")
            if beginning_net_assets != line_19_net_assets:
                _refused("balance sheet line 27 beginning",
                         "Beginning balance-sheet net assets do not agree with Part I line 19.",
                         "Reconcile Part II line 27, column (A), to Part I line 19 before printing.")
            out.append(f"  {'':<48} {'Beginning of year':>16} {'End of year':>16}")
            for key, (line, caption) in BALANCE_CAPTIONS.items():
                if key not in balance["beginning"] or key not in balance["end"]:
                    _refused(f"balance sheet line {line}", "Reviewed Form 990-EZ balance-sheet output is incomplete.",
                             "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
                out.append(f"  Line {line:>2}  {caption:<46} "
                           f"{_amount(str(line), balance['beginning'][key]):>16} "
                           f"{_amount(str(line), balance['end'][key]):>16}")
        else:
            for key in ("total_assets", "liabilities", "net_assets"):
                line, caption = BALANCE_CAPTIONS[key]
                if key not in balance:
                    _refused(f"balance sheet line {line}", "Reviewed Form 990-EZ balance-sheet output is incomplete.",
                             "Recalculate the reviewed Form 990-EZ balance sheet before printing.")
                out.append(f"  Line {line:>2}  {caption:<46} {_amount(str(line), balance[key]):>16}")
    if "program_services" in result or "total_program_service_expenses" in result:
        services = result.get("program_services")
        if not isinstance(services, list) or len(services) > 4 or "total_program_service_expenses" not in result:
            _refused("Part III", "Reviewed Form 990-EZ program-service output is incomplete.",
                     "Recalculate Part III with up to four complete program-service rows.")
        service_total = Decimal("0.00")
        out.append("Part III program services")
        for index, service in enumerate(services):
            line = str(28 + index)
            if (not isinstance(service, dict) or service.get("line") != line
                    or not isinstance(service.get("description"), str)
                    or not service["description"].strip()
                    or not isinstance(service.get("foreign_grants"), bool)):
                _refused(line, "Reviewed Form 990-EZ program-service row is invalid.",
                         "Recalculate Part III with a description and reviewed expense and grant amounts.")
            try:
                expenses = Decimal(service["expenses"])
                grants = Decimal(service["grants"])
            except Exception:
                _refused(line, "Reviewed Form 990-EZ program-service amounts are invalid.",
                         "Recalculate Part III using nonnegative reviewed amounts.")
            if expenses < 0 or grants < 0 or grants > expenses:
                _refused(line, "Reviewed program-service expenses or grants do not reconcile.",
                         "Reconcile the grants disclosure to the program-service expenses.")
            service_total += expenses
            foreign = "Yes" if service["foreign_grants"] else "No"
            out.append(f"  Line {line}  {service['description']} — expenses {_amount(line, expenses)}; "
                       f"grants {_amount(line, grants)}; foreign grants {foreign}")
        try:
            reported_service_total = Decimal(result["total_program_service_expenses"])
            reported_expenses = Decimal(result["total_expenses"])
        except Exception:
            _refused("32", "Reviewed Form 990-EZ program-service total is invalid.",
                     "Recalculate line 32 from the reviewed Part III rows.")
        if service_total != reported_service_total or service_total > reported_expenses:
            _refused("32", "Form 990-EZ program-service expenses do not reconcile to line 32 or line 17.",
                     "Reconcile the sum of lines 28a-31a to line 32 and line 17.")
        out.append(f"  Line 32  Total program service expenses {_amount('32', service_total)}")
    return "\n".join(out) + "\n"
