"""Thin reviewed-record adapter for Form 1120 corporate schedules."""
from .diagnostics import DiagnosticError, make
from .schedule_l import tie_out
from .schedule_m1 import reconcile
from .schedule_m2 import roll_forward


_M1_FIELDS = ("net_income_per_books", "federal_income_tax_per_books",
              "excess_capital_losses", "income_not_recorded_on_books",
              "expenses_not_deducted", "income_on_books_not_on_return",
              "deductions_not_charged_to_books")
_M2_FIELDS = ("beginning", "net_income_per_books", "other_increases",
              "cash_distributions", "stock_distributions", "property_distributions",
              "other_decreases")
_KNOWN = frozenset(("schedule_l", "schedule_m1", "schedule_m2"))


def _lines(values):
    return {key: f"{value:.2f}" for key, value in values.items()}


def _refused(section, message, fix):
    raise DiagnosticError(make("blocker", "Form 1120", section, message, fix))


def review_schedule_record(record: dict) -> dict:
    if not isinstance(record, dict) or not record:
        _refused("Schedules", "Form 1120 schedule review must be a non-empty mapping.",
                 "Provide a reviewed Schedule L, M-1, or M-2 mapping.")
    unknown = set(record) - _KNOWN
    if unknown:
        _refused("Schedules", f"Unsupported Form 1120 schedule section: {sorted(unknown)[0]}.",
                 "Use only the reviewed Schedule L, M-1, and M-2 sections.")
    output = {}
    if "schedule_l" in record:
        value = record["schedule_l"]
        if not isinstance(value, dict):
            _refused("Schedule L", "Schedule L review must be a mapping.",
                     "Provide assets, liabilities, and equity mappings.")
        balanced, diagnostics = tie_out(value.get("assets"), value.get("liabilities"), value.get("equity"))
        if diagnostics:
            raise DiagnosticError(diagnostics[0])
        output["schedule_l"] = {"balanced": balanced}
    if "schedule_m1" in record:
        value = record["schedule_m1"]
        if not isinstance(value, dict):
            _refused("Schedule M-1", "Schedule M-1 review must be a mapping.",
                     "Provide all reviewed Schedule M-1 inputs.")
        output["schedule_m1"] = _lines(reconcile(*(value.get(key) for key in _M1_FIELDS)))
    if "schedule_m2" in record:
        value = record["schedule_m2"]
        if not isinstance(value, dict):
            _refused("Schedule M-2", "Schedule M-2 review must be a mapping.",
                     "Provide all reviewed Schedule M-2 inputs.")
        output["schedule_m2"] = _lines(roll_forward(*(value.get(key) for key in _M2_FIELDS)))
    return output
