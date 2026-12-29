"""Validation and Schedule 1 routing for 2024 Schedule F and Schedule E Part I results.

Only the 2024 rules already pinned in taxora.schedule_f and taxora.schedule_e are used here.
No 2025 or 2026 layout is applied: Schedule F line 34 (cash or accrual) goes to Schedule 1
line 6, and Schedule E Part I line 26 (through Schedule E line 41 when no other parts apply)
goes to Schedule 1 line 5. The caller supplies reviewed workpaper results.

Refused (ScheduleFE2024Error): a non-mapping result, another tax year, an explicitly
unreviewed result, missing/non-numeric lines, or a result whose own total does not
reconcile. The caller turns these into FromDataError at the return boundary.
"""
from __future__ import annotations
from taxora.diagnostics import DiagnosticError

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from taxora.schedule_e import schedule_e_total

ZERO = Decimal("0.00")
CENT = Decimal("0.01")


class ScheduleFE2024Error(DiagnosticError):
    default_form = 'Schedule F and Schedule E (Form 1040)'
    default_fix = 'Enter an exact amount for the 2024 farm or rental line named in the message, then recalculate.'
    pass


def _need(ok, message):
    if not ok:
        raise ScheduleFE2024Error(message)


def _amount(value, label, *, signed=True):
    if isinstance(value, bool) or value is None:
        raise ScheduleFE2024Error(f"{label} must be an amount.")
    try:
        number = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise ScheduleFE2024Error(f"{label} must be an amount.") from None
    if not number.is_finite():
        raise ScheduleFE2024Error(f"{label} must be a finite amount.")
    if not signed and number < 0:
        raise ScheduleFE2024Error(f"{label} cannot be negative.")
    return number.quantize(CENT, rounding=ROUND_HALF_UP)


def _reviewed(kind, result):
    if "reviewed" in result:
        _need(result["reviewed"] is True,
              f"{kind} must be reviewed (reviewed=True).")


def resolve_schedule_f_2024(result):
    """Validate a 2024 Schedule F result (cash or accrual). Returns its Schedule 1 line 6 text."""
    _need(type(result) is dict, "schedule_f must be a 2024 Schedule F result mapping.")
    _need(result.get("form") == "Schedule F (Form 1040)",
          "schedule_f must be the result of taxora.schedule_f compute_cash_method or compute_accrual_method.")
    _need(result.get("tax_year") == 2024,
          "schedule_f must be a 2024 Schedule F result; build it with tax_year=2024.")
    _need(result.get("method") in ("cash", "accrual"),
          "schedule_f must say method cash or accrual.")
    _reviewed("schedule_f", result)
    lines = result.get("lines")
    _need(type(lines) is dict and all(k in lines for k in ("9", "33", "34")),
          "Schedule F result needs lines 9, 33 and 34.")
    line9 = _amount(lines["9"], "Schedule F line 9")
    line33 = _amount(lines["33"], "Schedule F line 33")
    line34 = _amount(lines["34"], "Schedule F line 34")
    _need(line34 == line9 - line33,
          "Schedule F line 34 must equal line 9 less line 33; rebuild the Schedule F result.")
    return f"{line34:.2f}"


def resolve_schedule_e_2024(result):
    """Validate a 2024 Schedule E Part I result. Returns its Schedule E line 41 text."""
    _need(type(result) is dict, "schedule_e must be a 2024 Schedule E Part I result mapping.")
    _need(result.get("tax_year") == 2024,
          "schedule_e must be a 2024 Schedule E Part I result; build it with tax_year=2024.")
    _reviewed("schedule_e", result)
    _need(type(result.get("properties")) is list, "Schedule E result needs the properties list.")
    for key in ("line23a", "line23b", "line24", "line25", "line26"):
        _need(key in result, f"Schedule E result needs {key}.")
        _amount(result[key], f"Schedule E {key}", signed=key in ("line26",))
    line24 = _amount(result["line24"], "Schedule E line 24")
    line25 = _amount(result["line25"], "Schedule E line 25")
    line26 = _amount(result["line26"], "Schedule E line 26")
    _need(line26 == line24 - line25,
          "Schedule E line 26 must equal line 24 less line 25; rebuild the Schedule E result.")
    try:
        summary = schedule_e_total(part1=result, partnerships=[], estates_trusts=[])
    except ValueError as exc:
        raise ScheduleFE2024Error(f"Schedule E Part I result could not be totalled: {exc}") from None
    line41 = _amount(summary["line41"], "Schedule E line 41")
    _need(line41 == line26,
          "Schedule E line 41 must equal line 26 when Parts II, III and IV do not apply.")
    return f"{line41:.2f}"


def apply_2024_schedule_fe(part1, trace, *, schedule_f=None, schedule_e=None):
    """Put 2024 Schedule F/E amounts on Schedule 1 part 1 and record the reviewed trace.

    ``part1`` is the mutable Schedule 1 part 1 mapping from form1040_from_data. No
    manual line 5 or line 6 may already exist. Returns a list of notes.
    """
    notes = []
    if schedule_e is not None:
        _need("5" not in part1, "Schedule 1 line 5 comes from Schedule E; don't enter it too.")
        line41 = resolve_schedule_e_2024(schedule_e)
        part1["5"] = line41
        trace["schedule_e"] = dict(schedule_e, reviewed=True)
        trace["schedule_e_summary"] = {"line41": line41, "parts_ii_iii_iv": "not supplied"}
        notes.append("Schedule E Part I line 26 flows to Schedule 1 line 5 as Schedule E line 41.")
    if schedule_f is not None:
        _need("6" not in part1, "Schedule 1 line 6 comes from Schedule F; don't enter it too.")
        line34 = resolve_schedule_f_2024(schedule_f)
        part1["6"] = line34
        trace["schedule_f"] = dict(schedule_f, reviewed=True)
        notes.append("Schedule F line 34 flows to Schedule 1 line 6.")
    return notes
