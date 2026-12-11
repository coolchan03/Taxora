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
    """years: list of dicts in order: {'line1','line4','line3','line30_deduction','line5_limit_inputs'...}.

    Simplified roll: each dict gives line 1 (current interest), line 3 (partner excess), line 4 (floor plan),
    and line 30 (current deduction, from the Section IV limitation). Carryforward in = prior year line 31.
    Returns per-year {'line2', 'line5', 'line30', 'line31'} and checks line 30 <= line 5.
    """
    if type(years) is not list or not years:
        raise ValueError("At least one tax year is required.")
    out = []
    carry = ZERO
    for y in years:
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
