"""Shared reviewed-input parsing for the small niche 2025 return modules."""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

ZERO = Decimal("0.00")


def amount(form, line, label, value, *, signed=False):
    """A dollar amount with at most two cents; negative only when signed."""
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(form, line, f"{label} is not a dollar amount with at most two cents.", f"Enter {label}.")
    if not signed and v < ZERO:
        raise refuse(form, line, f"{label} cannot be negative.", f"Correct {label}.")
    return v


def lines(form, given, known, *, signed=()):
    """Parse a {line: amount} mapping; unknown line numbers are refused and missing lines are zero."""
    given = dict(given or {})
    for key in given:
        if key not in known:
            raise refuse(form, str(key), "This line is not an entry line in this calculation.",
                         "Remove it; computed lines cannot be entered.")
    return {k: amount(form, k, f"line {k}", given.get(k, "0"), signed=k in signed) for k in known}


def require_reviewed(form, line, reviewed):
    if reviewed is not True:
        raise refuse(form, line, "Inputs are not reviewed.", "Review the entries and set reviewed.")
