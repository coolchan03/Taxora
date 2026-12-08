"""Form 2441 (2025) Part III Dependent Care Benefits, lines 12-31.

Line structure from the printed 2025 form (f2441--2025.pdf, Sequence No. 21, page 2). Part III
is computed here. Its line 31 is the amount that goes on Part II line 3 when Part III is
completed (printed instruction on line 3).

Not built: Part I (care provider rows; the form prints no computed line in Part I, and how its
column (e) total relates to Part II line 2 is in the instructions, which are not in references/).
Line 10 Credit Limit Worksheet is also not built: it is in the instructions, not the form text;
form2441.credit() still requires the caller to supply line 10. Line 19 for married filing separately
(instructions) and the line 5 student/disabled rules (instructions) are refused rather than guessed.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

ZERO = Decimal("0")


class Form2441Part3Error(DiagnosticError):
    """Backward-compatible structured refusal for Form 2441 Part III inputs."""


def _refused(line, message, fix):
    raise Form2441Part3Error(make("blocker", "Form 2441", line, message, fix))


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        _refused(label, f"Form 2441 {label}: {exc}", "Enter a valid reviewed amount for this line.")
    if v < 0:
        _refused(label, f"Form 2441 {label} cannot be negative.",
                 "Enter a nonnegative reviewed amount for this line.")
    return v


def part3(*, benefits_12, carryover_13="0", forfeited_14="0", qualified_16, earned_18,
          spouse_earned_19=None, mfs=False, qualifying_persons, sole_prop_22="0",
          sole_prop_flag_22=False, column_d_total_30):
    """Return printed Form 2441 Part III lines 12-31 as cent strings.

    benefits_12: dependent care benefits received in 2025 (line 12).
    carryover_13 / forfeited_14: grace-period carryover in, and forfeited or carried to 2026.
    qualified_16: qualified expenses incurred in 2025 (line 16).
    earned_18: earned income (line 18). spouse_earned_19: spouse's earned income when filing
      jointly; None means "all others", which uses line 18.
    mfs: married filing separately. Refused: line 19 and line 21 for MFS depend on instructions.
    qualifying_persons: integer, sets the line 27 limit of $3,000 (one) or $6,000 (two or more).
    sole_prop_flag_22 / sole_prop_22: line 22 "Yes" (True) with the amount, or "No" (False).
    column_d_total_30: Part II column (d) total, excluding any benefits on line 28 (line 30).
    """
    if mfs:
        _refused("19", "Form 2441 Part III MFS rules need the instructions and are not built.",
                 "Complete the MFS dependent-care-benefit rules before using Part III.")
    if type(qualifying_persons) is not int or qualifying_persons < 1:
        _refused("27", "Form 2441 needs at least one qualifying person.",
                 "Enter at least one reviewed qualifying person.")

    l12 = _amt(benefits_12, "line 12")
    l13 = _amt(carryover_13, "line 13")
    l14 = _amt(forfeited_14, "line 14")
    l15 = l12 + l13 - l14
    if l15 < 0:
        _refused("14", "Form 2441 line 14 cannot exceed lines 12 and 13 combined.",
                 "Review forfeited benefits against benefits received and carryover amounts.")
    l16 = _amt(qualified_16, "line 16")
    l17 = min(l15, l16)
    l18 = _amt(earned_18, "line 18")
    l19 = l18 if spouse_earned_19 is None else _amt(spouse_earned_19, "line 19")
    l20 = max(ZERO, min(l17, l18, l19))
    l21 = Decimal("5000")
    l22 = _amt(sole_prop_22, "line 22") if sole_prop_flag_22 else ZERO
    l23 = l15 - l22
    l24 = max(ZERO, min(l20, l21, l22))
    l25 = max(ZERO, min(l20, l21) - l24) if sole_prop_flag_22 else min(l20, l21)
    l26 = max(ZERO, l23 - l25)
    l27 = Decimal("3000") if qualifying_persons == 1 else Decimal("6000")
    l28 = l24 + l25
    l29 = max(ZERO, l27 - l28)
    l30 = _amt(column_d_total_30, "line 30")
    l31 = min(l29, l30)

    lines = {"12": l12, "13": l13, "14": l14, "15": l15, "16": l16, "17": l17, "18": l18,
             "19": l19, "20": l20, "21": l21, "22": l22, "23": l23, "24": l24, "25": l25,
             "26": l26, "27": l27, "28": l28, "29": l29, "30": l30, "31": l31}
    out = {}
    for key, value in lines.items():
        q = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        out[key] = format(abs(q) if q == 0 else q, ".2f")
    return out
