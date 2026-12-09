"""Reviewed 2025 Form 990-EZ Part I and two-column Part II arithmetic."""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class Form990EZDiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 990-EZ inputs."""


REVENUE_CATEGORIES = ("contributions", "program_service", "membership", "investment",
                      "other_revenue")
EXPENSE_CATEGORIES = ("grants", "salaries", "professional_fees", "occupancy",
                      "other_expenses")
BALANCE_SHEET_ASSETS = ("cash", "land_buildings_equipment", "other_assets")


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


def _totals(line, categories, values):
    if not isinstance(values, Mapping) or set(values) != set(categories):
        _refused(line, f"Form 990-EZ {line} must contain exactly the reviewed categories.",
                 "Provide every category and enter zero explicitly where applicable.")
    normalized = {name: _amount(f"{line} {name}", values[name]) for name in categories}
    return normalized, sum(normalized.values(), money("0"))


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


def compute(*, tax_year, revenue, expenses, beginning_net_assets,
            other_changes="0", private_foundation=False,
            investment_income_tax=False, balance_sheet=None):
    if tax_year != 2025:
        _refused("tax year", "Only the reviewed 2025 Form 990-EZ rules are supported.",
                 "Select tax year 2025 or complete a source review for another year.")
    if private_foundation:
        _refused("organization type", "Private foundations are outside Form 990-EZ scope.",
                 "Prepare the applicable Form 990-PF return instead.")
    if investment_income_tax:
        _refused("tax", "Form 990-EZ investment-income tax is outside this core workpaper.",
                 "Complete the applicable tax computation before filing Form 990-EZ.")
    revenue_values, total_revenue = _totals("revenue", REVENUE_CATEGORIES, revenue)
    expense_values, total_expenses = _totals("expenses", EXPENSE_CATEGORIES, expenses)
    beginning = _amount("beginning net assets", beginning_net_assets)
    changes = _amount("other changes in net assets", other_changes)
    excess = total_revenue - total_expenses
    ending = beginning + excess + changes
    result = {"tax_year": tax_year, "revenue": revenue_values,
            "total_revenue": total_revenue, "expenses": expense_values,
            "total_expenses": total_expenses, "excess_or_deficit": excess,
            "beginning_net_assets": beginning, "other_changes": changes,
            "ending_net_assets": ending, "return_complete": False}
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
    if not isinstance(record, dict) or set(record) != required:
        raise Form990EZDiagnosticError(make("blocker", "Form 990-EZ", "review record",
            "Form 990-EZ review requires all bounded Part I/II fields.",
            "Provide revenue, expenses, net assets, and explicit unsupported-feature controls."))
    return compute(**record)
