"""Form 8990 carryforward roll-forward and Section III lines 23-25 (2025).

Source: `references/federal/irs/2025/f8990--2025.pdf`, SHA-256
60eb4a9747a67b859d3b286b21dc678e5a53ef481db38abca7de65f1cef7eaf5:
  - Section I line 2: disallowed business interest carryforward from prior years (does not apply to a partnership).
  - Section III line 23: current year business interest income; line 24: excess business interest income
    from pass-through entities (Schedule A line 44 col (g) and Schedule B line 46 col (d)); line 25 = 23 + 24.
  - Section IV line 31: disallowed expense is line 5 less line 29, floored at zero; a nonpartnership
    taxpayer carries it to next-year line 2, while a partnership reports it on current-year Part II line 32.
Each year: line 5 = lines 1 through 4; the allowed amount (line 30) comes from the reviewed Section IV
limitation. Partnership carryforward routing is kept separate and never rolls back into partnership line 2.
This roll does not compute future-year line 30 limits; callers must provide each reviewed year’s deduction.
"""
from decimal import Decimal

from taxora.money import money

FORM = "Form 8990 carryforward"
ZERO = Decimal("0.00")


def section3_lines_23_25(line23_current_bii, line24_passthrough_excess_bii) -> dict:
    l23 = money(str(line23_current_bii))
    l24 = money(str(line24_passthrough_excess_bii))
    if l23 < ZERO or l24 < ZERO:
        raise ValueError("Business interest income amounts cannot be negative.")
    return {"23": l23, "24": l24, "25": l23 + l24}


def roll_years(years, *, entity_type="nonpartnership", opening_carryforward="0.00") -> list:
    """Compute line 2 and lines 5, 29-32 for consecutive reviewed years.

    Each year supplies current lines 1, 3, 4 and 29, plus an optional explicit
    small-business-exception boolean. For nonpartnership taxpayers, line 31 becomes
    next year's line 2. Partnerships instead report line 31 on same-year Part II line 32.
    """
    if type(years) is not list or not years:
        raise ValueError("At least one tax year is required.")
    if entity_type not in ("nonpartnership", "partnership"):
        raise ValueError("entity_type must be 'nonpartnership' or 'partnership'.")
    carry = money(str(opening_carryforward))
    if carry < ZERO:
        raise ValueError("Opening carryforward cannot be negative.")
    if entity_type == "partnership" and carry != ZERO:
        raise ValueError("Partnerships do not carry a prior-year line 31 amount to line 2.")
    out = []
    for y in years:
        if type(y) is not dict or not {"line1", "line3", "line4", "line29"}.issubset(y) or set(y) - {
            "line1", "line3", "line4", "line29", "small_business_exception"
        }:
            raise ValueError("Each Form 8990 year requires lines 1, 3, 4, 29 and optional small-business status.")
        l1 = money(str(y["line1"]))
        l3 = money(str(y["line3"]))
        l4 = money(str(y["line4"]))
        l29 = money(str(y["line29"]))
        small_business = y.get("small_business_exception", False)
        if type(small_business) is not bool:
            raise ValueError("small_business_exception must be an explicit boolean when supplied.")
        if min(l1, l3, l4, l29) < ZERO:
            raise ValueError("Form 8990 interest amounts cannot be negative.")
        line2 = ZERO if entity_type == "partnership" else carry
        l5 = line2 + l1 + l3 + l4
        l30 = l5 if small_business else min(l5, l29)
        l31 = ZERO if small_business else max(l5 - l29, ZERO)
        line32 = l31 if entity_type == "partnership" else None
        carry_out = ZERO if entity_type == "partnership" else l31
        out.append({"line2": line2, "line5": l5, "line29": l29, "line30": l30, "line31": l31,
                    "line32": line32, "carry_out": carry_out})
        carry = carry_out
    return out
