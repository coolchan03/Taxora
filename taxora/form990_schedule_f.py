"""Schedule F (Form 990), Statement of Activities Outside the United States: Parts I-IV.

Sources (pinned, data/irs-990-schedules-pdf-sha256.json): f990sf.pdf and i990sf.pdf (Rev. December
2024, the continuous-use revision; checked 2026-12-22, no 2025-named file is posted). The 2025 Form
990 Part IV lines 14b, 15 and 16 send filers here.

- Part I line 3: one row per activity per region; line 3a is the first 17 rows, 3b the continuation
  rows, 3c their sum. Office and people totals count each once, so they are reviewed inputs checked
  against the rows. An investment row carries only columns (a), (d) and (f).
- Part II: only recipient organizations with more than $5,000 of grants; columns (a) and (b) are left
  blank, per the instructions. Lines 2 and 3 count the listed charities and the others.
- Part III: foreign individuals, when the aggregate is more than $5,000.
- Part IV: lines 1-6, all filers.
Part V must carry the line 2 monitoring procedures (grantmakers), the accounting method for each of
Parts I-III that has amounts, and how an estimated number of recipients was made.

Not built: whether Part IV of Form 990 requires the schedule (the $10,000 and $100,000 tests),
currency conversion, printing.
"""
from decimal import Decimal

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedule F (Form 990)"
ZERO = Decimal("0.00")
LIMIT = Decimal("5000")
ROWS_ON_PAGE = 17
REGIONS = ("Antarctica", "Central America and the Caribbean", "East Asia and the Pacific",
           "Europe (Including Iceland and Greenland)", "Middle East and North Africa", "North America",
           "Russia and Neighboring States", "South America", "South Asia", "Sub-Saharan Africa")
ACTIVITIES = ("grantmaking", "fundraising activities", "unrelated trade or business", "program services",
              "investments", "program-related investments", "conducting board meetings",
              "attending seminars and conferences")


def _amount(value, line):
    try:
        v = money(str(value))
    except ValueError:
        raise refuse(FORM, line, "Entry is not a dollar amount.", "Enter the amount or 0.")
    if v < ZERO:
        raise refuse(FORM, line, "Entry cannot be negative.", "Correct the amount.")
    return v


def _text(row, key, line):
    v = str(row.get(key) or "").strip()
    if not v:
        raise refuse(FORM, line, f"{key} is blank.", f"Enter {key}.")
    return v


def _count(value, line):
    if type(value) is not int or value < 0:
        raise refuse(FORM, line, "Enter a whole number of 0 or more.", "Enter the number.")
    return value


def _region(row, line):
    if row.get("region") not in REGIONS:
        raise refuse(FORM, line, "Region is not one of the instruction regions.",
                     "Use one of: " + "; ".join(REGIONS) + ".")
    return row["region"]


def _explained(part5, key, line):
    if not str((part5 or {}).get(key) or "").strip():
        raise refuse(FORM, line, "Part V needs this explanation.", f"Add the Part V entry '{key}'.")


def _reviewed(reviewed, line):
    if reviewed is not True:
        raise refuse(FORM, line, "Inputs are not reviewed.", "Review the foreign activity records and set reviewed.")


def _assistance(row, part, cash_column, noncash_column):
    cash = _amount(row.get("cash", "0"), f"{part} column {cash_column}")
    noncash = _amount(row.get("noncash", "0"), f"{part} column {noncash_column}")
    out = {"cash": cash, "noncash": noncash, "manner": "", "noncash_description": "", "valuation": ""}
    if cash:
        out["manner"] = _text(row, "manner", f"{part} manner of cash disbursement")
    if noncash:
        out["noncash_description"] = _text(row, "noncash_description", f"{part} description of noncash")
        out["valuation"] = _text(row, "valuation", f"{part} method of valuation")
    return out


def part1(activities, *, grantmaker, records_maintained=None, total_offices, total_people, part5,
          reviewed):
    """activities: {"region", "activity", "offices", "people", "description", "amount"}."""
    _reviewed(reviewed, "I")
    if type(grantmaker) is not bool:
        raise refuse(FORM, "I line 1", "State whether grants were made.", "Set grantmaker.")
    if grantmaker != (type(records_maintained) is bool):
        raise refuse(FORM, "I line 1", "Line 1 is answered Yes or No only by grantmakers.",
                     "Set records_maintained for a grantmaker, or leave it out.")
    if grantmaker:
        _explained(part5, "I line 2", "I line 2")
    if not activities:
        raise refuse(FORM, "I line 3", "No activity was entered.", "Enter the activities by region.")
    rows = []
    for a in activities:
        region = _region(a, "I line 3 column a")
        kind = a.get("activity")
        if kind not in ACTIVITIES:
            raise refuse(FORM, "I line 3 column d", "Activity type is not one in the instructions.",
                         "Use one of: " + "; ".join(ACTIVITIES) + ".")
        row = {"a": region, "d": kind, "e": "", "f": _amount(a.get("amount"), "I line 3 column f")}
        if kind == "investments":
            if a.get("offices") or a.get("people") or a.get("description"):
                raise refuse(FORM, "I line 3", "An investment row carries only columns (a), (d) and (f).",
                             "Remove offices, people and description.")
            row["b"] = row["c"] = None
        else:
            row["b"] = _count(a.get("offices"), "I line 3 column b")
            row["c"] = _count(a.get("people"), "I line 3 column c")
            if kind == "program services":
                row["e"] = _text(a, "description", "I line 3 column e")
        rows.append(row)
    _explained(part5, "I line 3 accounting method", "I line 3 column f")
    totals = {}
    for column, value, label in (("b", total_offices, "offices"), ("c", total_people, "people")):
        value = _count(value, f"I line 3c column {column}")
        counts = [r[column] for r in rows if r[column] is not None]
        if not max(counts, default=0) <= value <= sum(counts):
            raise refuse(FORM, f"I line 3c column {column}", f"Total {label} does not fit the rows.",
                         "Count each one once across regions.")
        totals[column] = value
    line3a = sum((r["f"] for r in rows[:ROWS_ON_PAGE]), ZERO)
    line3b = sum((r["f"] for r in rows[ROWS_ON_PAGE:]), ZERO)
    return {"1": records_maintained, "rows": rows, "3a": line3a, "3b": line3b,
            "3c": {"b": totals["b"], "c": totals["c"], "f": line3a + line3b},
            "revision": "Rev. December 2024"}


def part2(organizations, *, part5, reviewed):
    """organizations: {"region", "purpose", "cash", "noncash", "manner", "noncash_description",
    "valuation", "charity": bool} (501(c)(3), foreign charity or equivalency determination)."""
    _reviewed(reviewed, "II")
    rows, below = [], []
    for o in organizations:
        if type(o.get("charity")) is not bool:
            raise refuse(FORM, "II line 2", "State whether the recipient counts on line 2.", "Set charity.")
        row = {"c": _region(o, "II column c"), "d": _text(o, "purpose", "II column d"),
               "charity": o["charity"], **_assistance(o, "II", "e", "g")}
        (rows if row["cash"] + row["noncash"] > LIMIT else below).append(row)
    if rows:
        _explained(part5, "II accounting method", "II line 1")
    charities = sum(1 for r in rows if r["charity"])
    return {"rows": rows, "5000_or_less": below, "2": charities, "3": len(rows) - charities,
            "revision": "Rev. December 2024"}


def part3(assistance, *, part5, reviewed):
    """assistance: {"type", "region", "recipients", "estimated": bool, "cash", "noncash", "manner",
    "noncash_description", "valuation"}."""
    _reviewed(reviewed, "III")
    rows = []
    for g in assistance:
        if type(g.get("estimated")) is not bool:
            raise refuse(FORM, "III column c", "State whether the recipient count is estimated.",
                         "Set estimated.")
        row = {"a": _text(g, "type", "III column a"), "b": _region(g, "III column b"),
               "c": _count(g.get("recipients"), "III column c"),
               **_assistance(g, "III", "d", "f")}
        if not row["c"]:
            raise refuse(FORM, "III column c", "A row needs at least one recipient.", "Enter the number.")
        if g["estimated"]:
            _explained(part5, "III column c", "III column c")
        rows.append(row)
    total = sum((r["cash"] + r["noncash"] for r in rows), ZERO)
    required = total > LIMIT
    if required:
        _explained(part5, "III accounting method", "III")
    return {"rows": rows if required else [], "total": total, "required": required,
            "revision": "Rev. December 2024"}


def part4(answers, *, reviewed):
    """answers: {"1".."6": bool}."""
    _reviewed(reviewed, "IV")
    if set(answers) != set("123456") or any(type(v) is not bool for v in answers.values()):
        raise refuse(FORM, "IV", "Lines 1 through 6 each need Yes or No.", "Answer all six lines.")
    forms = {"1": "926", "2": "3520 / 3520-A", "3": "5471", "4": "8621", "5": "8865", "6": "5713"}
    return {"answers": {k: answers[k] for k in "123456"},
            "forms_to_consider": [forms[k] for k in "123456" if answers[k]],
            "revision": "Rev. December 2024"}
