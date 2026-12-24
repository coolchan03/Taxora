"""Schedule K-2 (Form 1065) Part VIII, Partnership's Interest in Foreign Corporation Income (Section 960),
with each partner's Schedule K-3 Part VIII.

Sources (2025): Schedule K-2 (Form 1065) 2025 Part VIII (f1065sk2--2025.pdf): line A the CFC's EIN or
reference ID, line B the separate category code, line C the passive grouping, line G the functional
currency; lines 1a-1m subpart F income groups, 2 recaptured subpart F income, 3 tested income group,
4 residual income group, 5 total; columns (i) country code, (ii) partnership's share of the foreign
corporation's net income, (iii) the foreign corporation's total net income (both functional currency),
(iv) the foreign corporation's current year foreign taxes for which credit is allowed (U.S. dollars).
Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf, Part VIII:
one Part VIII for each CFC and separate category (and passive grouping); income groups by unit, except
international boycott income, bribes, section 901(j) income and recaptured subpart F income, which
aren't reported by unit; two-letter country codes ("US" for U.S. source, never "various" or "OC") and
no country on line 5; column (iii) from Schedule Q (Form 5471) column (xvi) and column (iv) from its
column (xii); "On Schedule K-3, Part VIII, the partnership reports each partner's share of the net
income in the income group by unit and country", so column (ii) is split by the partners' shares and
columns (iii) and (iv), the foreign corporation's own figures, are carried as they are (the partner's
Form 1118 Schedule C ratio, `taxora/k3_part8_deemed_paid.py`, divides (ii) by (iii)).
"""
from decimal import Decimal
import re

from .individual_payroll import guided
from .k2_part2 import _amount, _fractions, split

ZERO = Decimal("0.00")
LINES = ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1j", "1k", "1l", "1m", "2", "3", "4")
NO_UNIT = {"1k", "1l", "1m", "2"}
CATEGORIES = {"PAS", "901j", "GEN"}
_CODE = re.compile(r"[A-Z]{2}")
_CUR = re.compile(r"[A-Z]{3}")


def _fail(where, message, fix):
    raise guided("Schedule K-2 (Form 1065) Part VIII", where, message, fix)


def build(sheet):
    """sheet = {"cfc_id", "category", "grouping", "functional_currency",
                "rows": [{"line", "unit", "country", "ii", "iii", "iv"}]}"""
    keys = {"cfc_id", "category", "grouping", "functional_currency", "rows"}
    if type(sheet) is not dict or set(sheet) != keys:
        _fail("inputs", "Part VIII needs " + ", ".join(sorted(keys)) + ".", "Give exactly those keys.")
    if type(sheet["cfc_id"]) is not str or not sheet["cfc_id"].strip() or sheet["cfc_id"] in ("FOREIGNUS", "APPLIED FOR"):
        _fail("line A", "Line A needs the CFC's EIN or reference ID number (not FOREIGNUS or APPLIED FOR).",
              "Enter the EIN or reference ID from Form 5471.")
    if sheet["category"] not in CATEGORIES:
        _fail("line B", "Line B is PAS, 901j or GEN.", "Enter the separate category code.")
    if (sheet["category"] == "PAS") != (type(sheet["grouping"]) is str and bool(sheet["grouping"].strip())):
        _fail("line C", "Line C takes the Regulations 1.904-4(c) grouping for passive category income only.",
              "Give the grouping for PAS, and null otherwise.")
    if type(sheet["functional_currency"]) is not str or not _CUR.fullmatch(sheet["functional_currency"]):
        _fail("line G", "Line G needs the foreign corporation's functional currency code, such as EUR.",
              "Enter a three-letter currency code.")
    rows, review, seen = [], [], set()
    for r in sheet["rows"] if type(sheet["rows"]) is list else _fail("rows", "rows must be a list.", "Give a list."):
        if type(r) is not dict or set(r) != {"line", "unit", "country", "ii", "iii", "iv"}:
            _fail("rows", "Each row needs line, unit, country, ii, iii and iv.", "Give each row those keys.")
        line = r["line"]
        if line not in LINES:
            _fail(f"line {line}", "Rows go on lines 1a-1m and 2-4 (line 5 is figured).", "Use one of those lines.")
        if line in NO_UNIT and r["unit"] is not None:
            _fail(f"line {line}", f"Line {line} isn't reported by unit.", "Set unit to null.")
        if line not in NO_UNIT and (type(r["unit"]) is not str or not r["unit"].strip()):
            _fail(f"line {line}", f"Line {line} is reported by unit.", "Name the unit (see Schedule Q (Form 5471)).")
        if type(r["country"]) is not str or not _CODE.fullmatch(r["country"]) or r["country"] in ("OC", "XX"):
            _fail(f"line {line}", "Column (i) needs a two-letter country code (US for U.S. source; not OC).",
                  "Enter the country code from IRS.gov/CountryCodes.")
        key = (line, r["unit"], r["country"])
        if key in seen:
            _fail(f"line {line}", "A line, unit and country is given twice.", "Combine the rows.")
        seen.add(key)
        cells = {c: _amount(r[c], f"line {line} column ({c})") for c in ("ii", "iii", "iv")}
        if cells["iv"] < 0:
            _fail(f"line {line}", "Column (iv) taxes can't be negative.", "Enter the taxes as zero or more.")
        if cells["iii"] != 0 and (cells["ii"] * cells["iii"] < 0 or abs(cells["ii"]) > abs(cells["iii"])):
            review.append(f"Line {line} {r['unit'] or ''} {r['country']}: the partnership's share (ii) is larger than, "
                          "or of a different sign from, the corporation's total (iii).")
        rows.append(dict(cells, line=line, unit=r["unit"], country=r["country"]))
    totals = {line: {c: sum((x[c] for x in rows if x["line"] == line), ZERO) for c in ("ii", "iii", "iv")}
              for line in LINES if any(x["line"] == line for x in rows)}
    line5 = {c: sum((x[c] for x in rows), ZERO) for c in ("ii", "iii", "iv")}
    countries = {x["country"] for x in rows}
    if any(len({x["country"] for x in rows if x["line"] == line}) > 1 for line in totals):
        review.append("Line D: a line has more than one source country; check the box and attach the statement.")
    return {"A": sheet["cfc_id"], "B": sheet["category"], "C": sheet["grouping"], "G": sheet["functional_currency"],
            "E_us_source": "US" in countries, "rows": rows, "line_totals": totals, "5": line5, "review": review,
            "source": "2025 Schedule K-2 (Form 1065) Part VIII; i1065s23 (2025) Part VIII"}


def schedules_k3(sheet, shares):
    """Each partner's Part VIII: its share of column (ii); columns (iii) and (iv) as the corporation reports them."""
    base = _fractions(shares)
    k2 = build(sheet)
    per = {p: [] for p in base}
    for r in sheet["rows"]:
        for p, amt in split(Decimal(r["ii"]), base).items():
            per[p].append(dict(r, ii=f"{amt:.2f}"))
    k3 = {p: build(dict(sheet, rows=rows)) for p, rows in per.items()}
    if sum((k3[p]["5"]["ii"] for p in k3), ZERO) != k2["5"]["ii"]:
        _fail("line 5", "The partners' column (ii) shares don't add up to Schedule K-2.", "Check the shares.")
    return {"k2": k2, "k3": k3}
