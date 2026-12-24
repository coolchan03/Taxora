"""Form 8865 (2025): categories of filer and the Schedule B, M-1, M-2 and N arithmetic.

Sources (pinned, data/irs-2025-pdf-sha256.json): f8865--2025.pdf and i8865--2025.pdf (Categories of Filers,
50% and 10% interest definitions, section 6046A reportable events).

Interests are the greatest of the capital, profits or deduction-and-loss percentages after constructive
ownership, supplied reviewed. Schedules K, L, the K-1 Part III amounts and K-2/K-3 Parts II-VII are in taxora/form8865_schedules.py. Not built: Schedules A to A-3, G, H, K-2/K-3 Parts I and VIII, M, O, P, section
721(c), penalties, the multiple-filer and other filing exceptions, and printing.
"""
from decimal import Decimal, InvalidOperation

from taxora.diagnostics import refuse
from taxora.niche_inputs import ZERO, lines, require_reviewed

FORM = "Form 8865"
SOURCES = {
    "f8865--2025.pdf": "5fabe647cb4e1392e759af19ece160f67d0bae4223ee3a5077171d5d90128adc",
    "i8865--2025.pdf": "f5cb52181d1f5951b9792aef105d20d3331475bd2b13a4c20e4ea64272ae652d",
}
SCHEDULE_B = ("1a", "1b", "2", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15", "16a", "16b",
              "17", "18", "19", "20")
SIGNED_B = ("4", "5", "6", "7")
M1 = ("1", "2", "3", "4", "6", "7")
M2 = ("1", "2a", "2b", "3", "4", "6a", "6b", "7")
N_RECEIVED = tuple(str(n) for n in range(1, 9))
N_PAID = tuple(str(n) for n in range(10, 19))


def _pct(label, value):
    try:
        v = Decimal(str(value))
    except InvalidOperation:
        v = None
    if v is None or not 0 <= v <= 100:
        raise refuse(FORM, "A", f"{label} must be a percentage from 0 to 100.", f"Enter {label}.")
    return v


def categories(*, interest, us_ten_percent_total, another_category1_filer, contributed_section_721,
               interest_after_contribution, value_contributed_12_months, direct_before, direct_after,
               reviewed, direct_at_last_event=None):
    """Which of the four categories apply. us_ten_percent_total adds every U.S. person's 10%+ interest."""
    require_reviewed(FORM, "A", reviewed)
    own, held = _pct("interest", interest), _pct("U.S. 10% total", us_ten_percent_total)
    after_gift = _pct("interest after contribution", interest_after_contribution)
    before, after = _pct("direct interest before", direct_before), _pct("direct interest after", direct_after)
    base = before if direct_at_last_event is None else _pct("direct interest at last event", direct_at_last_event)
    value = lines(FORM, {"3": value_contributed_12_months}, ("3",))["3"]
    one = own > 50
    two = not one and not another_category1_filer and own >= 10 and held > 50
    three = bool(contributed_section_721) and (after_gift >= 10 or value > 100000)
    four = before != after and ((before < 10 <= after) or (after < 10 <= before) or abs(after - base) >= 10)
    found = [n for n, yes in enumerate((one, two, three, four), 1) if yes]
    return {"categories": found, "must_file": bool(found), "sources": dict(SOURCES)}


def schedule_b(entries, *, reviewed):
    require_reviewed(FORM, "B-1a", reviewed)
    v = lines(FORM, entries, SCHEDULE_B, signed=SIGNED_B)
    if v["16b"] > v["16a"]:
        raise refuse(FORM, "B-16b", "Depreciation reported elsewhere exceeds line 16a.", "Correct line 16b.")
    out = dict(v)
    out["1c"] = v["1a"] - v["1b"]
    out["3"] = out["1c"] - v["2"]
    out["8"] = out["3"] + v["4"] + v["5"] + v["6"] + v["7"]
    out["16c"] = v["16a"] - v["16b"]
    out["21"] = sum((v[k] for k in SCHEDULE_B[7:14]), ZERO) + out["16c"] + v["17"] + v["18"] + v["19"] + v["20"]
    out["22"] = out["8"] - out["21"]
    return {"lines": out, "sources": dict(SOURCES)}


def schedules_m(m1, m2, *, reviewed):
    """Schedules M-1 and M-2; signed lines carry losses."""
    require_reviewed(FORM, "M-1", reviewed)
    a = lines(FORM, m1, M1, signed=("1",))
    b = lines(FORM, m2, M2, signed=("1", "3"))
    a["5"] = a["1"] + a["2"] + a["3"] + a["4"]
    a["8"] = a["6"] + a["7"]
    a["9"] = a["5"] - a["8"]
    b["5"] = b["1"] + b["2a"] + b["2b"] + b["3"] + b["4"]
    b["8"] = b["6a"] + b["6b"] + b["7"]
    b["9"] = b["5"] - b["8"]
    return {"m1": a, "m2": b, "sources": dict(SOURCES)}


def schedule_n(columns, *, reviewed):
    """columns: {"a".."d": {line: amount}}; lines 20 and 21 are maximum loan balances, not totalled."""
    require_reviewed(FORM, "N", reviewed)
    out = {}
    for key, given in columns.items():
        if key not in ("a", "b", "c", "d"):
            raise refuse(FORM, "N", "Schedule N has columns (a) to (d).", "Use a, b, c or d.")
        v = lines(FORM, given, N_RECEIVED + N_PAID + ("20", "21"))
        v["9"] = sum((v[k] for k in N_RECEIVED), ZERO)
        v["19"] = sum((v[k] for k in N_PAID), ZERO)
        out[key] = v
    return {"columns": out, "sources": dict(SOURCES)}
