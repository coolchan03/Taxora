"""Schedule K-2 (Form 1065) Part III, Section 4, Foreign Taxes, and the partners' Schedule K-3 shares.

Sources (2025):
- Schedule K-2 (Form 1065) 2025, Part III, Section 4 (f1065sk2--2025.pdf, pages 7-8): line 1
  direct (section 901 or 903) foreign taxes with a Paid or Accrued box and rows A-F, line 2
  reduction of taxes (rows A, C, D, E, F and G; B reserved), line 3 foreign tax redeterminations
  with related tax year, date tax paid and a contested-tax box, lines 4-6 reserved. Columns:
  (a) type of tax; (b) section 951A category, U.S. and foreign; (c) foreign branch, (d) passive
  and (e) general category, each U.S., foreign and partner; (f) other (category code); (g) total.
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf,
  pages 18-19: skip Section 4 when no creditable section 901 or 903 taxes are paid or accrued;
  check only one of Paid (cash method) or Accrued (accrual method); one row per country and type
  of tax, with the codes WHTD, WHTP, WHTB, WHTR, WHTI, ECI, OTHS, OTHR and OTH; never "various"
  or "OC"; line 1 isn't reduced by line 2 and holds no redeterminations; line 2 is entered as a
  negative number and not by country; line 3 is the change from a redetermination, negative when
  the tax went down, with no line 3 entry when an AAR is filed for it; Example 12.
- Schedule K-3 Part III Section 4 carries each partner's distributive share.
- Form 1120-S: Schedule K-2 (Form 1120-S) 2025 Part III Section 3 (f1120sk2--2025.pdf, pages 7-8)
  has the same lines and columns with "Shareholder" in place of "Partner"; the *_partner cells
  hold what the shareholder sources. Each shareholder's share is the pro rata share.
"""
from decimal import Decimal
import re

from .individual_payroll import WorkpaperError, guided
from .k2_part2 import ZERO, _amount, _fractions, split

TYPES = {"WHTD", "WHTP", "WHTB", "WHTR", "WHTI", "ECI", "OTHS", "OTHR", "OTH"}
CELLS = ("b_us", "b_foreign", "c_us", "c_foreign", "c_partner", "d_us", "d_foreign", "d_partner",
         "e_us", "e_foreign", "e_partner", "f")
REDUCTIONS = {"A": "Taxes on foreign mineral income", "C": "International boycott provisions",
              "D": "Failure-to-file penalties", "E": "Taxes with respect to splitter arrangements",
              "F": "Taxes on foreign corporate distributions", "G": "Other"}
_CODE = re.compile(r"[A-Z]{2}")
_YEAR = re.compile(r"\d{4}")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def _cells(given, what):
    if type(given) is not dict or not given or set(given) - set(CELLS):
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", what,
            f"{what} needs amounts under: " + ", ".join(CELLS) + ".",
            "Supply every listed amount column for " + what + ".")
    row = dict.fromkeys(CELLS, ZERO)
    for k, v in given.items():
        row[k] = _amount(v, f"{what} {k}")
    row["g"] = sum((row[k] for k in CELLS), ZERO)
    return row


def _country(code, what):
    if type(code) is not str or not _CODE.fullmatch(code) or code in ("OC", "XX"):
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", what,
            f"{what} needs a two-letter country code from IRS.gov/CountryCodes "
                             "(not \"various\" or \"OC\").",
            "Enter a two-letter country code for " + what + ".")
    return code


def build(q, *, category_code=None):
    """q = {"method": "paid"|"accrued",
            "line1": [{"country", "type", "amounts": {cell: "0.00"}}],
            "line2": {"A".."G": {cell: "-0.00"}},
            "line3": [{"country", "related_year", "date_paid", "contested", "aar_filed", "amounts"}]}"""
    if type(q) is not dict or not {"method", "line1"} <= set(q) or set(q) - {"method", "line1", "line2", "line3"}:
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Lines 1 to 3",
            "Part III Section 4 needs method and line1 (and may give line2, line3).",
            "Supply method and line1.")
    if q["method"] not in ("paid", "accrued"):
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
            "Check one box on line 1: paid (cash method) or accrued (accrual method).",
            "Set method to paid or accrued.")
    if type(q["line1"]) is not list or not q["line1"]:
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
            "Section 4 is completed only when creditable foreign taxes are paid or accrued; "
                             "line1 needs at least one row.",
            "Add a line 1 row, or omit Section 4 when there are no creditable foreign taxes.")
    review, seen, rows = [], set(), []
    for r in q["line1"]:
        if type(r) is not dict or set(r) != {"country", "type", "amounts"}:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
                "Each line 1 row needs country, type and amounts.",
                "Give each row country, type and amounts.")
        code = _country(r["country"], "Line 1")
        if r["type"] not in TYPES:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
                "Line 1 type of tax must be one of " + ", ".join(sorted(TYPES)) + ".",
                "Choose a tax type this message lists.")
        if (code, r["type"]) in seen:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
                f"Line 1 lists {code} {r['type']} twice; give one row per country and type.",
                "Combine the amounts into one row per country and type.")
        seen.add((code, r["type"]))
        row = _cells(r["amounts"], f"Line 1 {code} {r['type']}")
        if any(row[k] < ZERO for k in CELLS):
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 1",
                "Line 1 taxes paid or accrued can't be negative; report changes on line 3.",
                "Enter zero or more on line 1 and report changes on line 3.")
        rows.append(dict(row, country=code, type=r["type"]))
    rows.sort(key=lambda x: (x["country"], x["type"]))
    if len(rows) > 6:
        review.append(f"Line 1 has {len(rows)} rows; rows past F go on an attached statement.")
    line2 = {}
    for k, v in (q.get("line2") or {}).items():
        if k not in REDUCTIONS:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 2",
                "Line 2 rows are A, C, D, E, F and G (B is reserved).",
                "Use rows A, C, D, E, F or G.")
        row = _cells(v, f"Line 2{k}")
        if any(row[c] > ZERO for c in CELLS):
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 2",
                "Line 2 reductions are entered as negative numbers.",
                "Enter reductions as negative numbers.")
        line2[k] = row
    if "G" in line2:
        review.append("Line 2G (other reductions) needs an attached statement giving the reason.")
    line3 = []
    for r in q.get("line3") or []:
        if type(r) is not dict or set(r) != {"country", "related_year", "date_paid", "contested", "aar_filed", "amounts"}:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 3",
                "Each line 3 row needs country, related_year, date_paid, contested, aar_filed "
                                 "and amounts.",
                "Give each row all six listed fields.")
        code = _country(r["country"], "Line 3")
        if type(r["related_year"]) is not str or not _YEAR.fullmatch(r["related_year"]):
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 3",
                "Line 3 related tax year must be a four-digit year.",
                "Enter a four-digit related tax year.")
        if type(r["date_paid"]) is not str or not _DATE.fullmatch(r["date_paid"]):
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 3",
                "Line 3 date tax paid must be YYYY-MM-DD.",
                "Enter the date paid as YYYY-MM-DD.")
        if type(r["contested"]) is not bool or type(r["aar_filed"]) is not bool:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Line 3",
                "Line 3 contested and aar_filed must be true or false.",
                "Set contested and aar_filed to true or false.")
        if r["aar_filed"]:
            review.append(f"The {code} {r['related_year']} redetermination is left off line 3 because an AAR "
                          "is filed (or will be timely filed) for it.")
            continue
        row = _cells(r["amounts"], f"Line 3 {code}")
        line3.append(dict(row, country=code, related_year=r["related_year"], date_paid=r["date_paid"],
                          contested=r["contested"]))
        if r["contested"]:
            review.append(f"The contested {code} tax needs the statement for Form 7204 and Schedule L (Form 1118) "
                          "or Schedule C (Form 1116).")
    if line3:
        review.append("Line 3 redeterminations need the Schedule L (Form 1118) or Schedule C (Form 1116) "
                      "Parts I and II statement.")
    uses_f = any(row["f"] != ZERO for row in rows + list(line2.values()) + line3)
    if uses_f and (type(category_code) is not str or not category_code.strip()):
        raise guided("Schedule K-2 (Form 1065) Part III Section 4", "Column (f)",
            "Column (f) amounts need the category code printed in its header.",
            "Enter the category code printed in the column (f) header.")

    def total(rs):
        out = dict.fromkeys(CELLS + ("g",), ZERO)
        for r in rs:
            for c in out:
                out[c] += r[c]
        return out

    review.append("Attach the statement of dates paid or accrued and exchange rates for lines 1 through 3 "
                  "(Part I box 4).")
    return {"method": q["method"], "line1": {"rows": rows, "total": total(rows)},
            "line2": {"rows": line2, "total": total(line2.values())},
            "line3": {"rows": line3, "total": total(line3)}, "category_code": category_code,
            "review": review, "source": "2025 Schedule K-2 (Form 1065) Part III Section 4; i1065s23 (2025) pages 18-19"}


def schedules_k3(q, shares, *, category_code=None):
    """Each partner's Part III Section 4: the partner's share of every cell of every row."""
    base = _fractions(shares)
    k2 = build(q, category_code=category_code)
    per = {p: {"method": q["method"], "line1": [], "line2": {}, "line3": []} for p in base}

    def cut(amounts):
        out = {p: {} for p in base}
        for k, v in amounts.items():
            for p, a in split(Decimal(v), base).items():
                out[p][k] = str(a)
        return out

    for r in q["line1"]:
        for p, a in cut(r["amounts"]).items():
            per[p]["line1"].append(dict(r, amounts=a))
    for k, v in (q.get("line2") or {}).items():
        for p, a in cut(v).items():
            per[p]["line2"][k] = a
    for r in q.get("line3") or []:
        for p, a in cut(r["amounts"]).items():
            per[p]["line3"].append(dict(r, amounts=a))
    k3 = {p: build(v, category_code=category_code) for p, v in per.items()}
    for line in ("line1", "line2", "line3"):
        if sum(k3[p][line]["total"]["g"] for p in k3) != k2[line]["total"]["g"]:
            raise guided("Schedule K-2 (Form 1065) Part III Section 4", f"Schedule K-3 {line}",
                f"The Schedules K-3 don't add up to Schedule K-2 {line}.",
                "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}
