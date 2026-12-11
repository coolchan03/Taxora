"""Form 8990 carryforward roll-forward across years and Section III lines 23-25 (2025). Draft.

Sources (read-only, references/federal/irs/2025/f8990--2025.pdf):
  - Section I line 2: disallowed business interest carryforward from prior years (does not apply to a partnership).
  - Section III line 23: current year business interest income; line 24: excess business interest income
    from pass-through entities (Schedule A line 44 col (g) and Schedule B line 46 col (d)); line 25 = 23 + 24.
  - Section IV line 31: disallowed business interest expense = line 5 - line 30 (zero or less = 0) and
    is the carryforward to the next year (the form's Carryforward block).
Each year: line 5 = line 1 + line 2 + line 3 + line 4; the deduction (line 30) comes from the Section IV
limitation (taxora/business_interest_8990.py form8990); the disallowed amount rolls to next year's line 2.
Refused: negative carryforward, missing year inputs. Schedules A and B amounts are caller inputs.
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


def roll_years(years) -> list:
    """Roll Form 8990 line 2 from one tax year to the next.

    Each year gives current line 1, pass-through line 3, floor-plan line 4,
    and reviewed line 30. Prior-year line 31 becomes the next year's line 2.
    The line-30 limit must be independently computed for that year's form.
    """
    if type(years) is not list or not years:
        raise ValueError("At least one tax year is required.")
    out = []
    carry = ZERO
    for y in years:
        if type(y) is not dict or set(y) != {"line1", "line3", "line4", "line30"}:
            raise ValueError("Each Form 8990 year requires exactly lines 1, 3, 4 and 30.")
        l1 = money(str(y["line1"]))
        l3 = money(str(y["line3"]))
        l4 = money(str(y["line4"]))
        l30 = money(str(y["line30"]))
        if min(l1, l3, l4, l30) < ZERO:
            raise ValueError("Form 8990 interest amounts cannot be negative.")
        l5 = carry + l1 + l3 + l4
        if l30 > l5:
            raise ValueError("Line 30 deduction cannot exceed line 5 total business interest expense.")
        l31 = l5 - l30
        out.append({"line2": carry, "line5": l5, "line30": l30, "line31": l31})
        carry = l31
    return out
