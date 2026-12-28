"""Arizona Form 301 (nonrefundable individual credits and recapture) and Form 309 (credit for taxes paid to another state or country), 2025.

Official forms ADOR 10127 (25) and 10136 (25) with their instructions, hash-pinned in data/az-2025-sources-sha256.json.
Form 301 uses credits up to line 33: first the two that cannot be carried forward (line 2 other-state, line 14 military family relief), then form order.
What is left of the others is reported as the carryforward. The claim forms behind the other lines are entered as totals.
Form 309 is one state at a time. Page 2 (residents of two states) is a schedule of its own; its column (d) amounts go into Part 1.
"""
from taxora._state_lines import ZERO, whole
from taxora._state_sheet import ratio, sheet, total
from taxora.release_scope import require_state_package
from .diagnostics import refuse

_CREDITS = ("research activities 308i", "taxes paid another state 309", "solar devices 310", "water conservation 312", "pollution control 315",
            "charitable organizations 321", "public schools 322", "private school tuition 323", "agricultural pollution 325", "school site 331",
            "national guard 333", "s corporation tuition 335i", "small business investment 338", "military family relief 340",
            "s corporation displaced students 341i", "renewable energy 343", "new employment 345", "basic research 346", "certified tuition 348",
            "foster care organizations 352", "healthy forest 353", "affordable housing 354", "entity level tax 355")
_NO_CARRY = (2, 14)


@sheet("AZ", "AZ Form 301", "; ".join(("" if i == 5 else f"{i}a {w}; ") + ("" if i in _NO_CARRY else f"{i}b {w} carryover") for i, w in enumerate(_CREDITS, 1)) +
       "; 26 tax; 27 recapture motion picture 334; 28 recapture qualified facilities 349; 29 recapture affordable housing 354; "
       "32 family and dependent credits; 59 credits used on 301 sbi")
def compute_301(l):
    """Line 60 goes to Form 140 line 51, Form 140PY line 61 or Form 140NR line 60; line 30 to the recapture line above it."""
    require_state_package("AZ")
    for i in range(1, 24):
        l[f"{i}c"] = l.get(f"{i}a", ZERO) + l.get(f"{i}b", ZERO)          # line 5 has only a carryover
    l["25"] = total(l, *(f"{i}c" for i in range(1, 24)))
    l["30"] = total(l, "27", "28", "29")
    l["31"] = l["26"] + l["30"]
    l["33"] = max(ZERO, l["31"] - l["32"])
    if l["59"] > l["33"]:
        raise refuse('State AZ Credits', '59', "AZ Form 301 line 59 cannot be more than line 33. Lower the credits used on Form 301-SBI.", "AZ Form 301 line 59 cannot be more than line 33. Lower the credits used on Form 301-SBI.")
    room = l["33"] - l["59"]
    for i in sorted(range(1, 24), key=lambda i: (i not in _NO_CARRY, i)):
        l[str(i + 33)] = used = min(l[f"{i}c"], room)
        room -= used
        if i not in _NO_CARRY:
            l[f"{i}d"] = l[f"{i}c"] - used                    # carryforward to 2026
    l["58"] = total(l, *(str(i) for i in range(34, 57)))
    l["60"] = l["58"] + l["59"]


@sheet("AZ", "AZ Form 309", "2a-2c income reportable to both; 3a-3c part in arizona agi; 4a-4c part in other state agi; "
       "6x total from additional schedules; 7 arizona tax less other credits; 9 entire income taxed by arizona; 12 tax paid to other state; "
       "14 entire income taxed by other state", signed="2a 2b 2c 3a 3b 3c 4a 4b 4c 6x 9 14")
def compute_309(l):
    """7: tax after every credit but this one. 9: Arizona AGI before the age, blind, parent and dependent exemptions. 17 goes to Form 301 line 2."""
    require_state_package("AZ")
    for c in "abc":
        l["5" + c] = min(l["3" + c], l["4" + c])
    l["6"] = max(ZERO, total(l, "5a", "5b", "5c", "6x"))
    if l["6"] and (l["9"] <= 0 or l["14"] <= 0):
        raise refuse('State AZ Credits', '9', "AZ Form 309 needs the entire income taxed by Arizona (line 9) and by the other state (line 14).", "AZ Form 309 needs the entire income taxed by Arizona (line 9) and by the other state (line 14).")
    l["8"] = l["13"] = l["6"]
    l["10"], l["15"] = ratio(l["8"], l["9"], 4), ratio(l["13"], l["14"], 4)
    l["11"], l["16"] = whole(l["7"] * l["10"]), whole(l["12"] * l["15"])
    l["17"] = min(l["11"], l["16"])


_ROWS = ("1 wages", "2 interest", "3 dividends", "4 business", "5 gains", "6 rents and entities", "7 other income", "9e adjustment a", "9f adjustment b",
         "9g adjustment c")
_COLS = (("a", "federal"), ("b", "arizona"), ("c", "other state"), ("d", "other state source"))


def _row_boxes():
    for n, row in enumerate(_ROWS):
        words = row.split(" ", 1)[1]
        for col, what in _COLS:
            yield f"{col}{n + 1} {words} {what}"


@sheet("AZ", "AZ Form 309 income allocation", "; ".join(_row_boxes()), signed=" ".join(f"{c}{n}" for c in "abcd" for n in range(1, 8)))
def compute_309_allocation(l):
    """Only for a full-year Arizona resident who is also a resident of the other state. a-d are the columns; rows 8-10 are lines 9a-9c."""
    require_state_package("AZ")
    for c in "abcd":
        l[c + "11"] = total(l, *(f"{c}{n}" for n in range(1, 8)))      # line 8
        l[c + "12"] = total(l, f"{c}8", f"{c}9", f"{c}10")             # line 9d
        l[c + "13"] = l[c + "11"] - l[c + "12"]                        # line 10
