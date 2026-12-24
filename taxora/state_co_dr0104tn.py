"""Colorado 2025 Form DR 0104TN, Colorado Earned Income Tax Credit for ITIN Filers or Certain Filers Under Age 25,
eligibility Part 5 and lines 1-19, to DR 0104CR line 9.

Source (pinned in data/co-2025-sources-sha256.json): DR0104TN_2025.pdf (DR 0104TN 09/10/25, sha256 5edfa24a...),
read 2026-12-24:
  Checklist Parts 1-4 (the ITIN or under-25 reason, the disqualifiers, qualifying children, the no-child tests) are
    answered by the preparer (`checklist_met`). Part 5: investment income under $11,950, earned income at least $1,
    and both earned income and AGI under $19,104 / $50,434 / $57,310 / $61,555 by 0 / 1 / 2 / 3+ children
    ($26,214 / $57,554 / $64,430 / $68,675 joint).
  Section A: 5 = 2 + 3 + 4; 6 = 1 - 5; 8 = 6 + 7. Section B: 9c = 9a + 9b; 9e = 9c - 9d; 10c = 10a + 10b; 11.
  Section C: 12 = 8 + 9e + 10c + 11 (earned income); 13 = the federal EIC Table amount for line 12 (zero stops);
    14 = AGI; 16 = the table amount for line 14 unless 12 equals 14 or 14 is under $10,620 ($17,730 joint) with no
    children, or $23,350 ($30,470 joint) with children; 17 = the smaller of 13 and 16; 18 = 17 x 50%;
    19 = 18 x the DR 0104PN line 34 percentage (at most 100%) for a part-year resident.
Whole dollars, 50 cents up. Refused: an unreviewed input.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.release_scope import require_state_package

_P = "Colorado DR 0104TN"
ZERO = Decimal("0")
LIMITS = {False: (19104, 50434, 57310, 61555), True: (26214, 57554, 64430, 68675)}
PLATEAU = {(False, False): 10620, (False, True): 17730, (True, False): 23350, (True, True): 30470}
_LINES = ("1", "2", "3", "4", "7", "9a", "9b", "9d", "10a", "10b", "11")


def _whole(x):
    return Decimal(x).quantize(Decimal("1"), ROUND_HALF_UP)


def compute_dr0104tn(*, lines, federal_agi, qualifying_children=0, joint=False, investment_income="0",
                     checklist_met=False, under_25_basis=None, part_year_percentage=None, reviewed=False):
    require_state_package("CO")
    if reviewed is not True:
        raise ValueError(f"{_P} requires a reviewed input set.")
    if not isinstance(lines, dict) or set(lines) - set(_LINES):
        raise ValueError(f"{_P} lines takes " + ", ".join(_LINES) + ".")
    if under_25_basis not in (None, "", "not_specified_student", "specified_student", "homeless_youth",
                              "former_foster_youth"):
        raise ValueError(f"{_P} Section D: unknown basis {under_25_basis}.")
    kids = int(qualifying_children or 0)
    if not 0 <= kids:
        raise ValueError(f"{_P}: qualifying children cannot be negative.")
    signed = ("10a", "10b")
    l = {}
    for k in _LINES:
        x = _whole(Decimal(str(lines.get(k) or "0").replace(",", "")))
        if x < 0 and k not in signed:
            raise ValueError(f"{_P} line {k}: enter an amount of zero or more.")
        l[k] = x
    l["5"] = l["2"] + l["3"] + l["4"]
    l["6"] = l["1"] - l["5"]
    l["8"] = l["6"] + l["7"]
    l["9c"] = l["9a"] + l["9b"]
    l["9e"] = l["9c"] - l["9d"]
    l["10c"] = l["10a"] + l["10b"]
    l["12"] = l["8"] + l["9e"] + l["10c"] + l["11"]
    l["14"] = _whole(Decimal(str(federal_agi).replace(",", "")))
    limit = LIMITS[bool(joint)][min(kids, 3)]
    invest = Decimal(str(investment_income or "0"))
    l["part5"] = invest < 11950 and l["12"] >= 1 and l["12"] < limit and l["14"] < limit
    l["eligible"] = bool(checklist_met) and l["part5"]
    from taxora.eic_2025 import table_credit
    l["13"] = Decimal(table_credit(max(l["12"], ZERO), min(kids, 3), bool(joint))) if l["eligible"] else ZERO
    credit = ZERO
    if l["13"]:
        if l["12"] == l["14"] or l["14"] < PLATEAU[(kids > 0, bool(joint))]:
            l["17"] = l["13"]
        else:
            l["16"] = Decimal(table_credit(l["14"], min(kids, 3), bool(joint)))
            l["17"] = min(l["13"], l["16"])
        credit = l["18"] = _whole(l["17"] * Decimal("0.50"))
        if part_year_percentage not in (None, ""):
            pct = min(Decimal(str(part_year_percentage)), Decimal(100))
            if pct < 0:
                raise ValueError(f"{_P} line 19: the percentage cannot be negative.")
            credit = l["19"] = _whole(l["18"] * pct / 100)
    l["credit"] = credit
    l["section_d"] = under_25_basis or None
    return l
