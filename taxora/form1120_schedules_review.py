"""Thin reviewed-record adapter for Form 1120 corporate schedules."""
from decimal import Decimal
from .diagnostics import DiagnosticError, make
from .schedule_l import tie_out
from .schedule_m1 import reconcile
from .schedule_m2 import roll_forward
from .schedule_m3 import (part1_line11,
                           calculate_part2_income_total,
                           calculate_part3_expense_total,
                           calculate_part2_summary,
                           tie_part1_line11_to_part2_line30a,
                           tie_part2_line30d_to_page1_line28)


_M1_FIELDS = ("net_income_per_books", "federal_income_tax_per_books",
              "excess_capital_losses", "income_not_recorded_on_books",
              "expenses_not_deducted", "income_on_books_not_on_return",
              "deductions_not_charged_to_books")
_M2_FIELDS = ("beginning", "net_income_per_books", "other_increases",
              "cash_distributions", "stock_distributions", "property_distributions",
              "other_decreases")
_KNOWN = frozenset(("schedule_l", "schedule_m1", "schedule_m2", "schedule_m3"))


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
    if "schedule_m3" in record:
        value = record["schedule_m3"]
        if not isinstance(value, dict) or not isinstance(value.get("part1"), dict):
            _refused("Schedule M-3", "Schedule M-3 review must include Part I line mappings.",
                     "Provide all reviewed Schedule M-3 Part I lines and Part II tie values.")
        line11 = part1_line11(value["part1"])
        page1 = value.get("page1_line28")
        if "part2_summary" in value:
            summary = value["part2_summary"]
            if not isinstance(summary, dict):
                _refused("Schedule M-3", "Part II summary must provide reviewed lines 26, 27, and 28.",
                         "Provide all four columns for each non-mixed Form 1120 Part II subtotal.")
            part3_line39 = None
            if set(summary) == {"lines1_25", "part3_lines1_38", "line28"}:
                line26 = calculate_part2_income_total(summary["lines1_25"])
                part3_line39 = calculate_part3_expense_total(summary["part3_lines1_38"])
                line27 = {column: -amount for column, amount in part3_line39.items()}
            elif set(summary) == {"lines1_25", "line27", "line28"}:
                line26 = calculate_part2_income_total(summary["lines1_25"])
                line27 = summary["line27"]
            elif set(summary) == {"line26", "line27", "line28"}:
                line26 = summary["line26"]
                line27 = summary["line27"]
            else:
                _refused("Schedule M-3", "Part II summary must provide line 26 or detailed lines 1-25, Part II line 27 or detailed Part III lines 1-38, and line 28.",
                         "Provide reviewed four-column Part II subtotals or the detailed Part II/III lines required to calculate them.")
            calculated = calculate_part2_summary(
                line26=line26, line27=line27,
                line28=summary["line28"], part1_line11=line11,
                page1_line28=page1)
            output["schedule_m3"] = {
                "part1_line11": f"{line11:.2f}",
                "part2_line26": _lines(calculated["line26"]),
                "part2_line27": _lines(calculated["line27"]),
                "part2_line29a": _lines(calculated["line29a"]),
                "part2_line30": _lines(calculated["line30"]),
                "part2_line30a": f"{calculated['line30']['a']:.2f}",
                "part2_line30d": f"{calculated['line30']['d']:.2f}",
            }
            if part3_line39 is not None:
                output["schedule_m3"]["part3_line39"] = _lines(part3_line39)
        else:
            line30a = value.get("part2_line30a")
            line30d = value.get("part2_line30d")
            diagnostics = tie_part1_line11_to_part2_line30a(line11, line30a)
            if diagnostics:
                raise DiagnosticError(diagnostics[0])
            diagnostics = tie_part2_line30d_to_page1_line28(line30d, page1)
            if diagnostics:
                raise DiagnosticError(diagnostics[0])
            output["schedule_m3"] = {"part1_line11": f"{line11:.2f}",
                                      "part2_line30a": f"{Decimal(str(line30a)):.2f}",
                                      "part2_line30d": f"{Decimal(str(page1)):.2f}"}
    return output
