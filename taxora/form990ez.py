"""Reviewed 2025 Form 990-EZ Parts I-III arithmetic."""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money
from taxora.source_registry import require_verified


_FORM_990EZ_SOURCE = require_verified("f990ez", 2025)
_FORM_990EZ_INSTRUCTIONS = require_verified("i990ez", 2025)
SOURCE_EVIDENCE = {
    "form990ez": {"url": _FORM_990EZ_SOURCE.url, "sha256": _FORM_990EZ_SOURCE.sha256},
    "form990ez_instructions": {"url": _FORM_990EZ_INSTRUCTIONS.url,
                               "sha256": _FORM_990EZ_INSTRUCTIONS.sha256},
}


class Form990EZDiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 990-EZ inputs."""


REVENUE_CATEGORIES = ("contributions", "program_service", "membership", "investment",
                      "other_revenue")
EXPENSE_CATEGORIES = ("grants", "salaries", "professional_fees", "occupancy",
                      "other_expenses")
DETAILED_EXPENSE_CATEGORIES = (
    "grants", "member_benefits", "salaries", "professional_fees", "occupancy",
    "printing_postage_shipping", "other_expenses",
)
MAX_GROSS_RECEIPTS_FOR_990EZ = money("200000.00")
MAX_ASSETS_FOR_990EZ = money("500000.00")
BALANCE_SHEET_ASSETS = ("cash", "land_buildings_equipment", "other_assets")
PROGRAM_SERVICE_FIELDS = frozenset({"description", "expenses", "grants", "foreign_grants"})
REVENUE_DETAIL_FIELDS = frozenset({
    "asset_sale_proceeds", "asset_sale_basis_expenses", "gaming_gross",
    "fundraising_gross", "event_direct_expenses", "inventory_sales",
    "inventory_cost_of_goods_sold",
})


def _refused(line, message, fix):
    raise Form990EZDiagnosticError(make("blocker", "Form 990-EZ", line, message, fix))


def _amount(line, value):
    if value is None:
        _refused(line, f"Missing Form 990-EZ amount for {line}.",
                 "Enter a reviewed dollar amount; enter zero explicitly when applicable.")
    try:
        result = money(value)
    except (TypeError, ValueError) as exc:
        _refused(line, f"Invalid Form 990-EZ amount: {exc}",
                 "Enter a valid reviewed dollar amount.")
    if result < 0:
        _refused(line, "Form 990-EZ amounts cannot be negative.",
                 "Reconcile the reviewed books before calculating the return.")
    return result


def check_eligibility(*, gross_receipts, total_assets):
    """Check the 2025 Form 990-EZ gross-receipts and asset thresholds."""
    receipts = _amount("gross receipts", gross_receipts)
    assets = _amount("total assets", total_assets)
    eligible = (receipts < MAX_GROSS_RECEIPTS_FOR_990EZ
                and assets < MAX_ASSETS_FOR_990EZ)
    return {
        "gross_receipts": receipts,
        "total_assets": assets,
        "eligible_for_990ez": eligible,
        "recommended_form": "990-EZ" if eligible else "990",
    }


def _totals(line, categories, values):
    if not isinstance(values, Mapping) or set(values) != set(categories):
        _refused(line, f"Form 990-EZ {line} must contain exactly the reviewed categories.",
                 "Provide every category and enter zero explicitly where applicable.")
    normalized = {name: _amount(f"{line} {name}", values[name]) for name in categories}
    return normalized, sum(normalized.values(), money("0"))


def _expense_totals(values):
    if isinstance(values, Mapping) and set(values) == set(DETAILED_EXPENSE_CATEGORIES):
        normalized, total = _totals("expenses", DETAILED_EXPENSE_CATEGORIES, values)
        line_names = {
            "grants": "10", "member_benefits": "11", "salaries": "12",
            "professional_fees": "13", "occupancy": "14",
            "printing_postage_shipping": "15", "other_expenses": "16",
        }
        return normalized, total, {line_names[name]: normalized[name]
                                   for name in DETAILED_EXPENSE_CATEGORIES}
    normalized, total = _totals("expenses", EXPENSE_CATEGORIES, values)
    return normalized, total, None


def _revenue_details(values):
    if not isinstance(values, Mapping) or set(values) != REVENUE_DETAIL_FIELDS:
        _refused("revenue details", "Form 990-EZ additional revenue must contain all seven reviewed line inputs.",
                 "Provide lines 5a/5b, 6a/6b/6c, and 7a/7b, entering zero explicitly where applicable.")
    amounts = {name: _amount(name, values[name]) for name in REVENUE_DETAIL_FIELDS}
    lines = {
        "5a": amounts["asset_sale_proceeds"],
        "5b": amounts["asset_sale_basis_expenses"],
        "6a": amounts["gaming_gross"],
        "6b": amounts["fundraising_gross"],
        "6c": amounts["event_direct_expenses"],
        "7a": amounts["inventory_sales"],
        "7b": amounts["inventory_cost_of_goods_sold"],
    }
    lines["5c"] = lines["5a"] - lines["5b"]
    lines["6d"] = lines["6a"] + lines["6b"] - lines["6c"]
    lines["7c"] = lines["7a"] - lines["7b"]
    return lines


def _balance_sheet(values):
    if not isinstance(values, Mapping):
        _refused("balance sheet", "Form 990-EZ Part II requires the reviewed asset, liability, and net-asset categories.",
                 "Provide cash, land/buildings/equipment, other assets, liabilities, and net assets.")
    category_fields = set(BALANCE_SHEET_ASSETS) | {"liabilities", "net_assets"}

    def period_totals(period, amounts):
        if not isinstance(amounts, Mapping) or set(amounts) != category_fields:
            _refused(f"balance sheet {period}",
                     "Form 990-EZ balance sheet period must contain exactly the reviewed categories.",
                     "Provide cash, land/buildings/equipment, other assets, liabilities, and net assets for each period.")
        assets = {name: _amount(f"balance sheet {period} {name}", amounts[name])
                  for name in BALANCE_SHEET_ASSETS}
        liabilities = _amount(f"balance sheet {period} liabilities", amounts["liabilities"])
        try:
            net_assets = money(amounts["net_assets"])
        except (TypeError, ValueError) as exc:
            _refused(f"balance sheet {period} net assets", f"Invalid Form 990-EZ amount: {exc}",
                     "Enter a valid reviewed net-assets amount.")
        total_assets = sum(assets.values(), money("0"))
        total_liabilities_net_assets = liabilities + net_assets
        if total_assets != total_liabilities_net_assets:
            line = "balance sheet totals" if period == "end" else f"balance sheet {period} totals"
            _refused(line,
                     f"Form 990-EZ {period}-of-year assets {total_assets} do not equal liabilities plus net assets {total_liabilities_net_assets}.",
                     "Reconcile Part II lines 25-27 for this period before printing.")
        return {**assets, "total_assets": total_assets, "liabilities": liabilities,
                "net_assets": net_assets,
                "total_liabilities_net_assets": total_liabilities_net_assets}

    if set(values) == {"beginning", "end"}:
        return {period: period_totals(period, values[period])
                for period in ("beginning", "end")}
    if set(values) == category_fields:
        return period_totals("end", values)
    _refused("balance sheet", "Form 990-EZ Part II requires reviewed beginning- and end-of-year balances.",
             "Provide beginning and end mappings with cash, land/buildings/equipment, other assets, liabilities, and net assets.")


def _program_services(rows, total_expenses):
    if not isinstance(rows, (list, tuple)) or len(rows) > 4:
        _refused("program services", "Form 990-EZ Part III accepts up to four program-service rows.",
                 "Enter up to three largest programs and combine remaining programs on line 31.")
    normalized = []
    total = money("0")
    for index, row in enumerate(rows):
        line = str(28 + index)
        if not isinstance(row, Mapping) or set(row) != PROGRAM_SERVICE_FIELDS:
            _refused(line, "Each Form 990-EZ program-service row requires a description, expenses, grants, and foreign-grant indicator.",
                     "Provide all four reviewed fields for every program-service row.")
        description = row["description"]
        if not isinstance(description, str) or not description.strip():
            _refused(line, "Form 990-EZ program-service description cannot be blank.",
                     "Enter a short description of the program service or grant.")
        if not isinstance(row["foreign_grants"], bool):
            _refused(line, "Form 990-EZ foreign-grant indicator must be true or false.",
                     "Mark whether the reported program grants include foreign grants.")
        expenses = _amount(f"line {line} expenses", row["expenses"])
        grants = _amount(f"line {line} grants", row["grants"])
        if grants > expenses:
            _refused(line, "Program grants cannot exceed the expenses reported for that service.",
                     "Reconcile the grants disclosure to the program-service expense amount.")
        total += expenses
        normalized.append({"line": line, "description": description.strip(),
                           "expenses": expenses, "grants": grants,
                           "foreign_grants": row["foreign_grants"]})
    if total > total_expenses:
        _refused("32", "Total program-service expenses cannot exceed Form 990-EZ line 17 total expenses.",
                 "Reconcile program-service allocations to total expenses on line 17.")
    return normalized, total


def compute(*, tax_year, revenue, expenses, beginning_net_assets,
            other_changes="0", private_foundation=False,
            investment_income_tax=False, balance_sheet=None, program_services=None,
            exempt_status=None, revenue_details=None, eligibility_review=None):
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 990-EZ rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if private_foundation:
        _refused("organization type", "Private foundations are outside Form 990-EZ scope.",
                 "Prepare the applicable Form 990-PF return instead.")
    if investment_income_tax:
        _refused("tax", "Form 990-EZ investment-income tax is outside this core workpaper.",
                 "Complete the applicable tax computation before filing Form 990-EZ.")
    if exempt_status is not None and (not isinstance(exempt_status, str)
                                      or not exempt_status.strip()):
        _refused("exempt status", "Form 990-EZ exempt status must be a nonblank selection.",
                 "Select the organization's exemption type from Form 990-EZ item J.")
    if exempt_status in {"501(c)(3)", "501(c)(4)"} and not program_services:
        _refused("Part III", "Part III program-service reporting is required for this organization's exempt status.",
                 "Enter at least one reviewed program-service accomplishment and its expenses.")
    revenue_values, total_revenue = _totals("revenue", REVENUE_CATEGORIES, revenue)
    detail_lines = _revenue_details(revenue_details) if revenue_details is not None else None
    if detail_lines is not None:
        total_revenue += detail_lines["5c"] + detail_lines["6d"] + detail_lines["7c"]
    expense_values, total_expenses, expense_lines = _expense_totals(expenses)
    beginning = _amount("beginning net assets", beginning_net_assets)
    changes = _amount("other changes in net assets", other_changes)
    excess = total_revenue - total_expenses
    ending = beginning + excess + changes
    result = {"tax_year": tax_year, "revenue": revenue_values,
            "total_revenue": total_revenue, "expenses": expense_values,
            "total_expenses": total_expenses, "excess_or_deficit": excess,
            "beginning_net_assets": beginning, "other_changes": changes,
            "ending_net_assets": ending, "source_evidence": SOURCE_EVIDENCE,
            "return_complete": False}
    if detail_lines is not None:
        result["revenue_details"] = detail_lines
    if expense_lines is not None:
        result["expense_lines"] = expense_lines
    if exempt_status is not None:
        result["exempt_status"] = exempt_status.strip()
    if eligibility_review is not None:
        if (not isinstance(eligibility_review, Mapping)
                or set(eligibility_review) != {"gross_receipts", "total_assets"}):
            _refused("eligibility", "Form 990-EZ eligibility review requires gross receipts and total assets.",
                     "Provide both reviewed Form 990-EZ gross receipts and year-end total assets.")
        result["eligibility"] = check_eligibility(**eligibility_review)
    if program_services is not None:
        service_rows, service_total = _program_services(program_services, total_expenses)
        result["program_services"] = service_rows
        result["total_program_service_expenses"] = service_total
    if balance_sheet is not None:
        checked_balance_sheet = _balance_sheet(balance_sheet)
        if "beginning" in checked_balance_sheet:
            if checked_balance_sheet["beginning"]["net_assets"] != beginning:
                _refused("balance sheet line 27 beginning",
                         "Form 990-EZ beginning balance-sheet net assets do not agree with line 19.",
                         "Reconcile Part I line 19 to Part II line 27, column (A).")
            ending_net_assets = checked_balance_sheet["end"]["net_assets"]
        else:
            ending_net_assets = checked_balance_sheet["net_assets"]
        if ending_net_assets != ending:
            _refused("balance sheet net assets",
                     "Form 990-EZ balance-sheet net assets do not agree with ending net assets on line 21.",
                     "Reconcile Part II line 27, column (B), to Part I line 21 before calculating the return.")
        result["balance_sheet"] = checked_balance_sheet
    return result

def review_record(record):
    """Validate and calculate a reviewed Form 990-EZ record."""
    required={"tax_year","revenue","expenses","beginning_net_assets","other_changes",
              "private_foundation","investment_income_tax","balance_sheet"}
    optional = {"revenue_details", "program_services", "exempt_status", "eligibility_review"}
    if (not isinstance(record, dict) or not required.issubset(record)
            or set(record) - required - optional):
        raise Form990EZDiagnosticError(make("blocker", "Form 990-EZ", "review record",
            "Form 990-EZ review requires all bounded Part I/II fields.",
            "Provide revenue, expenses, net assets, and explicit unsupported-feature controls."))
    return compute(**record)
