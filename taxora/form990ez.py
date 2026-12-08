"""Reviewed 2025 Form 990-EZ Part I and Part II arithmetic."""

from collections.abc import Mapping

from taxora.diagnostics import DiagnosticError, make
from taxora.money import money


class Form990EZDiagnosticError(DiagnosticError):
    """Structured refusal for unsupported or inconsistent Form 990-EZ inputs."""


REVENUE_CATEGORIES = ("contributions", "program_service", "membership", "investment",
                      "other_revenue")
EXPENSE_CATEGORIES = ("grants", "salaries", "professional_fees", "occupancy",
                      "other_expenses")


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


def compute(*, tax_year, revenue, expenses, beginning_net_assets,
            other_changes="0", private_foundation=False,
            investment_income_tax=False):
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
    return {"tax_year": tax_year, "revenue": revenue_values,
            "total_revenue": total_revenue, "expenses": expense_values,
            "total_expenses": total_expenses, "excess_or_deficit": excess,
            "beginning_net_assets": beginning, "other_changes": changes,
            "ending_net_assets": ending, "return_complete": False}
