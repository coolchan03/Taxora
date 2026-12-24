"""Schedule K-2 (Form 1065) Part II, Foreign Tax Credit Limitation, and each partner's Schedule K-3 Part II.

Sources (2025):
- Schedule K-2 (Form 1065) 2025, Part II, Sections 1 and 2 (f1065sk2--2025.pdf): lines 1-24
  (gross income) and 25-55 (deductions), columns (a) U.S. source, (b) foreign branch, (c) passive,
  (d) general, (e) other (category code), (f) sourced by partner and (g) total. Lines 1-4, 6-8,
  10-15, 20 and 24 carry country rows A, B, C; line 32 carries SIC-code rows; lines 9, 19, 21-23
  and 51-53 are reserved.
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025), i1065s23--2025.pdf,
  pages 13-15: for each line "report the total for each country in column (g)"; a two-letter
  country code from IRS.gov/CountryCodes on each row, "US" for U.S. source, never "various" or
  "OC"; "XX" only in column (f) when the partner determines the source; no country for lines 16
  through 18; line 7 holds only ordinary dividends and line 8 only qualified dividends; line 24
  totals lines 1 through 23 and combines each country's income across lines into rows A, B, C;
  Examples 9 and 10.
- Line 54 combines lines 25 through 53 and line 55 subtracts line 54 from line 24 (printed form).
- Schedule K-3 carries each partner's distributive share of the same amounts (instructions,
  Part I note: "with the partner's distributive share of the amounts").
- Form 1120-S (form="1120s"): Schedule K-2 (Form 1120-S) 2025 Part II (f1120sk2--2025.pdf) has
  the same columns with (f) sourced by shareholder; line 5 is reserved, line 19 is section 951(a)
  inclusions by country and line 21 section 951A(a) inclusions with no country rows. The 2025
  Instructions for Schedules K-2 and K-3 (Form 1120-S) (i1120s23--2025.pdf) repeat the country
  rules and say rows A, B, C "don't need to equal the amount on line 24". Each shareholder's
  Schedule K-3 share is the pro rata share (the allocation's daily weights).

Amounts are dollars and cents (Decimal). A partner's share of each cell is rounded toward zero
to the cent and the leftover cents go to the largest remainders, so the partners' Schedules K-3
add up to Schedule K-2 cell by cell.
"""
from decimal import Decimal
from fractions import Fraction
import re

from .individual_payroll import WorkpaperError, guided

ZERO = Decimal("0")
COLUMNS = ("a", "b", "c", "d", "e", "f")
FOREIGN = {"b", "c", "d", "e"}
COUNTRY_LINES = {1, 2, 3, 4, 6, 7, 8, 10, 11, 12, 13, 14, 15, 20}
TOTAL_ONLY_INCOME = {5, 16, 17, 18}
DEDUCTION_LINES = set(range(25, 51))
SIC_LINES = {32}
RESERVED = {9, 19, 21, 22, 23, 51, 52, 53}
INCOME_LINES = COUNTRY_LINES | TOTAL_ONLY_INCOME
FORMS = {
    "1065": {"country": COUNTRY_LINES, "total_only": TOTAL_ONLY_INCOME, "reserved": RESERVED},
    "1120s": {"country": COUNTRY_LINES | {19}, "total_only": {16, 17, 18, 21},
              "reserved": {5, 9, 22, 23, 51, 52, 53}},
}
_CODE = re.compile(r"[A-Z]{2}")
_SIC = re.compile(r"\d{2,4}")
_ITEM_KEYS = {"line", "column", "amount", "country", "sic"}


def _amount(v, what):
    if type(v) is not str:
        raise guided("Schedule K-2 (Form 1065)", what,
            f"{what} must be a decimal string.",
            "Enter " + what + " as a decimal string.")
    try:
        d = Decimal(v)
    except Exception:
        raise guided("Schedule K-2 (Form 1065)", what,
            f"{what} must be a decimal string.",
            "Enter " + what + " as a decimal string.") from None
    if not d.is_finite() or d != d.quantize(Decimal("0.01")):
        raise guided("Schedule K-2 (Form 1065)", what,
            f"{what} must be given to the cent.",
            "Round " + what + " to no more than two decimals.")
    return d


def _line(v, form="1065"):
    if type(v) is not str or not v.isdigit():
        raise guided("Schedule K-2 (Form 1065)", "Part II line",
            "A Part II line must be given as a number string, such as \"11\".",
            "Give the line as a number string such as \"11\".")
    n = int(v)
    if n in FORMS[form]["reserved"]:
        raise guided("Schedule K-2 (Form 1065)", "Part II line",
            f"Part II line {n} is reserved for future use on the 2025 Schedule K-2.",
            "Move the amount off the reserved line.")
    if n not in FORMS[form]["country"] | FORMS[form]["total_only"] | DEDUCTION_LINES:
        raise guided("Schedule K-2 (Form 1065)", "Part II line",
            f"Part II line {n} is not an entry line (24, 54 and 55 are figured).",
            "Use an entry line; lines 24, 54 and 55 are figured.")
    return n


def _country(item, n, column, form="1065"):
    code = item.get("country")
    if n not in FORMS[form]["country"]:
        if code is not None:
            raise guided("Schedule K-2 (Form 1065)", "Part II country code",
                f"Part II line {n} takes no country code.",
                "Remove the country code from this line.")
        return None
    if type(code) is not str or not _CODE.fullmatch(code) or code == "OC":
        raise guided("Schedule K-2 (Form 1065)", "Part II country code",
            f"Part II line {n} needs a two-letter country code from IRS.gov/CountryCodes "
                             "(not \"various\" or \"OC\").",
            "Enter a two-letter country code from IRS.gov/CountryCodes.")
    if column == "a" and code != "US":
        raise guided("Schedule K-2 (Form 1065)", "Part II column (a)",
            f"Part II line {n}: U.S. source income (column (a)) takes the code US.",
            "Use country code US for U.S. source income.")
    if column in FOREIGN and code in ("US", "XX"):
        raise guided("Schedule K-2 (Form 1065)", "Part II country code",
            f"Part II line {n}: foreign source income (column ({column})) needs the "
                             "foreign country or U.S. territory code.",
            "Enter the foreign country or U.S. territory code.")
    return code


def build(items, *, category_code=None, form="1065"):
    """Schedule K-2 Part II from entered items.

    items: [{"line": "11", "column": "c", "amount": "400.00", "country": "FR"}, ...];
    line 32 rows take "sic" (the SIC code) in place of a country. category_code is the code
    printed in the column (e) header and is required when column (e) holds an amount.
    """
    if form not in FORMS:
        raise guided("Schedule K-2", "form", "form must be 1065 or 1120s.", "Set form to 1065 or 1120s.")
    if type(items) is not list:
        raise guided("Schedule K-2 (Form 1065)", "Part II items",
            "Part II items must be a list.",
            "Supply the items as a list.")
    cells = {}
    review = []
    used_e = False
    for item in items:
        if type(item) is not dict or not {"line", "column", "amount"} <= set(item) or set(item) - _ITEM_KEYS:
            raise guided("Schedule K-2 (Form 1065)", "Part II items",
                "Each Part II item needs line, column and amount (and country or sic).",
                "Give each item line, column and amount, with only country or sic besides.")
        n = _line(item["line"], form)
        column = item["column"]
        if column not in COLUMNS:
            raise guided("Schedule K-2 (Form 1065)", "Part II columns",
                "A Part II column must be a, b, c, d, e or f ((g) is figured).",
                "Set column to a, b, c, d, e or f.")
        amount = _amount(item["amount"], f"Part II line {n} column ({column})")
        code = _country(item, n, column, form)
        if code == "XX" and column != "f":
            raise guided("Schedule K-2 (Form 1065)", "Part II column (f)",
                "Code XX goes only in column (f), for income the partner sources.",
                "Use code XX only in column (f).")
        if n in SIC_LINES:
            sic = item.get("sic")
            if type(sic) is not str or not _SIC.fullmatch(sic):
                raise guided("Schedule K-2 (Form 1065)", "Part II line 32",
                    "Line 32 (R&E expenses) rows need the SIC code.",
                    "Enter the SIC code for the R&E expense row.")
            key = sic
        else:
            if "sic" in item:
                raise guided("Schedule K-2 (Form 1065)", "Part II SIC code",
                    f"Part II line {n} takes no SIC code.",
                    "Remove the SIC code from this line.")
            key = code
        if column == "e":
            used_e = True
        row = cells.setdefault(n, {}).setdefault(key, dict.fromkeys(COLUMNS, ZERO))
        row[column] += amount
    if used_e and (type(category_code) is not str or not category_code.strip()):
        raise guided("Schedule K-2 (Form 1065)", "Part II column (e)",
            "Column (e) amounts need the category code printed in its header.",
            "Enter the category code printed in the column (e) header.")
    if category_code is not None and not used_e:
        raise guided("Schedule K-2 (Form 1065)", "Part II column (e)",
            "A column (e) category code is given but column (e) is empty.",
            "Remove the category code, or enter the column (e) amounts.")
    return _assemble(cells, category_code, review, form)


def _row(values):
    out = dict(values)
    out["g"] = sum((values[c] for c in COLUMNS), ZERO)
    return out


def _sum(rows):
    total = dict.fromkeys(COLUMNS, ZERO)
    for r in rows:
        for c in COLUMNS:
            total[c] += r[c]
    return _row(total)


def _assemble(cells, category_code, review, form="1065"):
    country_lines, total_only = FORMS[form]["country"], FORMS[form]["total_only"]
    lines = {}
    for n in sorted(cells):
        rows = cells[n]
        keyed = n in country_lines or n in SIC_LINES
        entry = {"total": _sum(rows.values())}
        if keyed:
            label = "sic" if n in SIC_LINES else "country"
            entry["rows"] = [dict(_row(rows[k]), **{label: k}) for k in sorted(rows)]
            if len(rows) > 3:
                review.append(f"Line {n} has {len(rows)} rows; rows past C go on an attached schedule "
                              "in the Part II format.")
        lines[str(n)] = entry
    by_country = {}
    for n in country_lines & set(cells):
        for code, values in cells[n].items():
            acc = by_country.setdefault(code, dict.fromkeys(COLUMNS, ZERO))
            for c in COLUMNS:
                acc[c] += values[c]
    line24 = {"total": _sum([lines[str(n)]["total"] for n in country_lines | total_only if str(n) in lines]),
              "rows": [dict(_row(by_country[k]), country=k) for k in sorted(by_country)]}
    if len(by_country) > 3:
        review.append(f"Line 24 combines {len(by_country)} countries; rows past C go on an attached schedule.")
    untracked = [n for n in sorted(total_only) if str(n) in lines]
    if untracked:
        review.append("Lines " + ", ".join(map(str, untracked)) + " carry no country, so line 24's country "
                      "rows don't include them; line 24's total does.")
    line54 = _sum([lines[str(n)]["total"] for n in DEDUCTION_LINES if str(n) in lines])
    line55 = {c: line24["total"][c] - line54[c] for c in COLUMNS + ("g",)}
    lines["24"], lines["54"], lines["55"] = line24, {"total": line54}, {"total": line55}
    return {"lines": lines, "category_code": category_code, "review": review,
            "form": form,
            "source": ("2025 Schedule K-2 (Form 1065) Part II; i1065s23 (2025) pages 13-15" if form == "1065" else
                       "2025 Schedule K-2 (Form 1120-S) Part II; i1120s23 (2025), Part II")}


def _fractions(shares):
    if type(shares) is dict and shares and all(type(f) is Fraction for f in shares.values()):
        if sum(shares.values()) != 1 or min(shares.values()) < 0:
            raise guided("Schedule K-3", "shares", "The owners' shares must add up to 1.",
                         "Correct the shares so they add up to 1.")
        return dict(shares)
    if type(shares) is not dict or not shares:
        raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 shares",
            "Schedule K-3 needs each partner's share as {partner: {numerator, denominator}}.",
            "Supply each partner's share as numerator and denominator.")
    out = {}
    for pid, f in shares.items():
        if type(f) is not dict or set(f) != {"numerator", "denominator"} \
                or not all(type(f[k]) is int for k in f) or f["denominator"] <= 0 or f["numerator"] < 0:
            raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 shares",
                f"Partner {pid}'s share must be whole numerator and positive denominator.",
                "Enter a whole numerator of zero or more and a positive denominator.")
        out[pid] = Fraction(f["numerator"], f["denominator"])
    if sum(out.values()) != 1:
        raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 shares",
            "The partners' shares must add up to 1.",
            "Correct the partners' shares so they add up to 1.")
    return out


def split(amount, fractions):
    """Split a signed amount in cents by fractions, exact to the cent (largest remainders)."""
    sign = -1 if amount < ZERO else 1
    cents = int(abs(amount) * 100)
    exact = {p: Fraction(cents) * f for p, f in fractions.items()}
    floor = {p: int(v) for p, v in exact.items()}
    for p in sorted(fractions, key=lambda p: (-(exact[p] - floor[p]), p))[:cents - sum(floor.values())]:
        floor[p] += 1
    return {p: (Decimal(sign * floor[p]) / 100).quantize(Decimal("0.01")) for p in fractions}


def schedules_k3(items, shares, *, category_code=None, special=None, form="1065"):
    """Each partner's Schedule K-3 Part II: the partner's share of every entered cell, then the
    partner's own lines 24, 54 and 55. special = {line: shares} overrides the shares for a line
    (a special allocation under the partnership agreement)."""
    base = _fractions(shares)
    special = special or {}
    if type(special) is not dict:
        raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 special allocations",
            "special must map a line to the partners' shares for that line.",
            "Supply special as a map from line to partner shares.")
    by_line = {}
    for line, s in special.items():
        f = _fractions(s)
        if set(f) != set(base):
            raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 special allocations",
                f"The special allocation for line {line} must list the same partners.",
                "List the same partners as the base shares.")
        by_line[str(_line(line, form))] = f
    k2 = build(items, category_code=category_code, form=form)
    per = {p: [] for p in base}
    for item in items:
        f = by_line.get(str(int(item["line"])), base)
        for p, amt in split(Decimal(item["amount"]), f).items():
            per[p].append(dict(item, amount=str(amt)))
    k3 = {p: build(rows, category_code=category_code, form=form) for p, rows in per.items()}
    for key in ("24", "54", "55"):
        for c in COLUMNS + ("g",):
            if sum(k3[p]["lines"][key]["total"][c] for p in k3) != k2["lines"][key]["total"][c]:
                raise guided("Schedule K-2 (Form 1065)", "Schedule K-3 totals",
                    f"The Schedules K-3 don't add up to Schedule K-2 line {key}.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}
