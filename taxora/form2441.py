"""Form 2441 (2025) Child and Dependent Care Expenses, Part II credit lines 3 through 11.

Line structure and the decimal-amount table on line 8 come from the printed 2025 form
(f2441--2025.pdf, Sequence No. 21). Credit Limit Worksheet (line 10) is not in the printed form
text, so the tax liability limit is a required caller input and is never inferred.

Not built (refused or required as explicit inputs): Part I care provider detail (caller
supplies the qualified expense total), Part III dependent care benefits (lines 12-31), line 9b
(Worksheet A, 2024 expenses paid in 2025; caller supplies 0 explicitly), and MFS treatment
(caller must not use this for MFS unless the instructions' exception applies).
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make
import json

ZERO = Decimal("0")

# (upper limit of line 7 band, decimal amount for line 8), from the printed 2025 table.
# Line 7 at or below the upper limit uses that band; above 43,000 the rate is 0.20.
RATE_BANDS = (
    (Decimal("15000"), Decimal("0.35")), (Decimal("17000"), Decimal("0.34")),
    (Decimal("19000"), Decimal("0.33")), (Decimal("21000"), Decimal("0.32")),
    (Decimal("23000"), Decimal("0.31")), (Decimal("25000"), Decimal("0.30")),
    (Decimal("27000"), Decimal("0.29")), (Decimal("29000"), Decimal("0.28")),
    (Decimal("31000"), Decimal("0.27")), (Decimal("33000"), Decimal("0.26")),
    (Decimal("35000"), Decimal("0.25")), (Decimal("37000"), Decimal("0.24")),
    (Decimal("39000"), Decimal("0.23")), (Decimal("41000"), Decimal("0.22")),
    (Decimal("43000"), Decimal("0.21")),
)
TOP_RATE = Decimal("0.20")


class Form2441Error(DiagnosticError):
    """Backward-compatible structured refusal for Form 2441 inputs."""


def _refused(line, message, fix):
    raise Form2441Error(make("blocker", "Form 2441", line, message, fix))


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        _refused(label, f"Form 2441 {label}: {exc}", "Enter a valid reviewed amount for this line.")
    if v < 0:
        _refused(label, f"Form 2441 {label} cannot be negative.",
                 "Enter a nonnegative reviewed amount for this line.")
    return v


def decimal_for_agi(line7):
    for upper, rate in RATE_BANDS:
        if line7 <= upper:
            return rate
    return TOP_RATE


def credit(*, qualified_expenses, qualifying_persons, earned_income, spouse_earned_income=None,
           agi, worksheet_a_9b="0", tax_limit):
    """Return printed Form 2441 Part II lines 3-11 as cent strings.

    qualified_expenses: total of Part II column (d) (line 2), before the cap.
    qualifying_persons: integer count (1 or more); sets the $3,000 or $6,000 cap on line 3.
    spouse_earned_income: required when filing jointly; None means "all others" (line 4 used).
    tax_limit: amount from the Credit Limit Worksheet (line 10), required and never inferred.
    """
    if type(qualifying_persons) is not int or qualifying_persons < 1:
        _refused("3", "Form 2441 needs at least one qualifying person.",
                 "Enter at least one reviewed qualifying person.")
    expenses = _amount(qualified_expenses, "line 2 column (d)")
    cap = Decimal("3000") if qualifying_persons == 1 else Decimal("6000")
    line3 = min(expenses, cap)
    line4 = _amount(earned_income, "line 4 earned income")
    line5 = line4 if spouse_earned_income is None else _amount(spouse_earned_income, "line 5 spouse earned income")
    line6 = max(ZERO, min(line3, line4, line5))
    line7 = _amount(agi, "line 7 AGI")
    rate = decimal_for_agi(line7)
    line9a = line6 * rate
    line9b = _amount(worksheet_a_9b, "line 9b")
    line9c = line9a + line9b
    line10 = _amount(tax_limit, "line 10 tax liability limit")
    line11 = min(line9c, line10)
    rounded = {"3": line3, "4": line4, "5": line5, "6": line6, "7": line7, "8": rate, "9a": line9a, "9b": line9b,
               "9c": line9c, "10": line10, "11": line11}
    out = {}
    for key, value in rounded.items():
        if key == "8":
            out[key] = format(value, ".2f")
            continue
        q = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        out[key] = format(abs(q) if q == 0 else q, ".2f")
    return out


def review_record(record):
    """Validate a reviewed Form 2441 Part II/III record for desktop integration."""
    if not isinstance(record, dict):
        _refused("record", "Form 2441 review must be an object.", "Provide reviewed Form 2441 inputs.")
    out = {}
    if "part2" in record:
        values = record["part2"]
        if not isinstance(values, dict):
            _refused("part2", "Form 2441 Part II review must be an object.", "Provide reviewed Part II inputs.")
        out["part2"] = credit(**values)
    if "part3" in record:
        from taxora.form2441_part3 import part3
        values = record["part3"]
        if not isinstance(values, dict):
            _refused("part3", "Form 2441 Part III review must be an object.", "Provide reviewed Part III inputs.")
        out["part3"] = part3(**values)
    if not out or any(key not in ("part2", "part3") for key in record):
        _refused("record", "Form 2441 review contains an unsupported section.", "Use part2 and/or part3 reviewed inputs.")
    return json.loads(json.dumps(out, sort_keys=True))
