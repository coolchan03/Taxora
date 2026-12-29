"""Schedules K-2 and K-3 (Form 8865), tax year 2025: calculation engine.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 8865) 2025, f8865sk2--2025.pdf (14 pages).
- Schedule K-3 (Form 8865) 2025, f8865sk3--2025.pdf (15 pages).
- Instructions for Schedules K-2 and K-3 (Form 8865) (2025), i8865k23--2025.pdf.

The Form 8865 schedules differ from Forms 1065 and 1120-S: they have eight parts, with
Part III Sections 1-5, Part IV (FDII, Form 8993), Part V distributions, Part VI section
951(a)(1)/951A inclusions, Part VII PFIC information and Part VIII BEAT (section 59A)
information. Line groups, reserved lines and captions below are taken from the pinned
8865 forms, not copied from another form's schedule.

Computed arithmetic (stated by the pinned form or instructions):
- Part II: column (g) = columns (a)-(f); line 24 = lines 1-23; line 54 = lines 25-50;
  line 55 = line 24 - line 54; line 24 country rows combine every country-keyed income line.
  Line 5 (guaranteed payments) and lines 16-18 carry no country; lines 9, 19 and 21-23 are
  reserved on the 2025 Form 8865 Schedule K-2.
- Part III Section 1: column (g) = (a)-(f); line 2 (2A + 2B) total ties to Part II line 32.
- Part III Section 2: line 6a = lines 1 + 2 - (3 + 4 + 5); lines 6b-6d cannot exceed 6a;
  column (g) totals (a)-(f). Line 2 is the sections 734(b)/743(b) adjustment (signed).
- Part III Section 3: column (f) total = columns (a) through (e).
- Part III Section 4: foreign taxes as on the pinned form (lines 1-3; rows A-F/A-C).
- Part III Section 5: lines 1-2 (743(b) positive/negative adjustments; lines 3-4 reserved);
  column (h) total = columns (a) through (g).
- Part IV Section 2: lines 9-11 column (d) = (a) + (b) + (c); line 12 has column (d) only.
  Part IV Section 3: line 14F = (14A + 14B) - (14C + 14D + 14E) per column.
- Part V: columns (h) = (e) x (g) and (i) = (f) x (g), rounded half-up to the cent.
- Part VI: line 1 = sum of CFC rows A-K for each column (d)-(n).
- Part VII: Section 2 column (o) = column (m) - column (n).
- Part VIII Section 1: lines 1c-4c = column (a) minus column (b) (instructions, lines 1c-4c).
  Section 2: line 19 column (c) = lines 7-16 column (c) minus lines 17 and 18 column (c)
  (the printed line 19 formula). Lines 17 and 18 are column (c) amounts only.

Each Schedule K-3 part is the partner's distributive share of the Schedule K-2 amounts.
Shares are exact fractions {numerator, denominator} adding to 1; amounts are split to the
cent by largest remainders so the Schedules K-3 add back to Schedule K-2 cell by cell.

Refused: every rule stated on the pinned forms/instructions (reserved lines, bad codes,
missing cells, shares not adding to 1, K-3 totals that do not add back, unsupported
entries such as line 19 columns (a)/(b) or Schedule K-3 Part VIII for an individual or
S corporation partner). The section 951/951A/960 computations, Form 8991/8993 and the
PFIC computations are not built. No filing-readiness claim.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import datetime as _dt
import re

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedules K-2 and K-3 (Form 8865)"
SOURCE = ("2025 Schedules K-2 and K-3 (Form 8865); Instructions for Schedules K-2 and K-3 "
          "(Form 8865) (2025)")
ZERO = Decimal("0.00")
COLUMNS = ("a", "b", "c", "d", "e", "f")
FOREIGN = {"b", "c", "d", "e"}
TAX_TYPES = {"WHTD", "WHTP", "WHTB", "WHTR", "WHTI", "ECI", "OTHS", "OTHR", "OTH"}
TAX_CELLS = ("b_us", "b_foreign", "c_us", "c_foreign", "c_partner", "d_us", "d_foreign",
             "d_partner", "e_us", "e_foreign", "e_partner", "f")
TAX_REDUCTIONS = {"A": "Taxes on foreign mineral income", "C": "International boycott provisions",
                  "D": "Failure-to-file penalties", "E": "Taxes with respect to splitter arrangements",
                  "F": "Taxes on foreign corporate distributions", "G": "Other"}
_CODE = re.compile(r"[A-Z]{2}")
_SIC = re.compile(r"\d{2,4}")
_SIC3 = re.compile(r"\d{3}")
_PLACEHOLDERS = {"FOREIGNUS", "APPLIED FOR"}

# Part II line groups on Schedule K-2 (Form 8865), pages 1-5.
P2_RESERVED = {9, 19, 21, 22, 23}
P2_COUNTRY = {1, 2, 3, 4, 6, 7, 8, 10, 11, 12, 13, 14, 15, 20}
P2_TOTAL_ONLY = {5, 16, 17, 18}
P2_DEDUCTIONS = set(range(25, 51))
P2_DEDUCTION_RESERVED = {51, 52, 53}
P2_SIC = {32}
P2_ENTRY = (set(range(1, 24)) - P2_RESERVED) | P2_DEDUCTIONS


def _refuse(line, message, fix):
    raise refuse(FORM, line, message, fix)


def _amount(value, label, line, *, nonneg=False):
    if value is None:
        _refuse(line, f"Missing {label}; enter 0.00 if none.",
                f"Enter {label} as a dollar amount (0.00 if none).")
    if isinstance(value, bool) or isinstance(value, float):
        _refuse(line, f"{label} must be an exact decimal string.",
                f"Enter {label} as a dollar amount with at most two decimals.")
    text = value.strip() if isinstance(value, str) else str(value)
    try:
        result = money(text)
    except ValueError:
        _refuse(line, f"{label} must be a dollar amount with at most two decimals.",
                f"Enter {label} as a dollar amount such as 1234.56.")
    if nonneg and result < ZERO:
        _refuse(line, f"{label} cannot be negative.", f"Enter {label} as zero or more.")
    return result


def _text(value, label, line, *, required=True):
    if not isinstance(value, str):
        _refuse(line, f"{label} must be text.", f"Enter {label} as text.")
    text = value.strip()
    if required and not text:
        _refuse(line, f"{label} is required.", f"Enter {label}.")
    return text


def _bool(value, label, line):
    if not isinstance(value, bool):
        _refuse(line, f"{label} must be true or false.", f"Answer {label} true or false.")
    return value


def _mapping(value, label, line):
    if not isinstance(value, dict):
        _refuse(line, f"{label} must be an object.", f"Supply {label} as a JSON object.")
    return value


def _fractions(shares):
    if not isinstance(shares, dict) or not shares:
        _refuse("Shares", "Shares must be {id: {numerator, denominator}} for each partner.",
                "Supply each partner's share as a numerator and positive denominator.")
    out = {}
    for pid, share in shares.items():
        if (not isinstance(pid, str) or not pid.strip() or not isinstance(share, dict)
                or set(share) != {"numerator", "denominator"}
                or not all(type(share[k]) is int for k in share)
                or share["denominator"] <= 0 or share["numerator"] < 0):
            _refuse("Shares", f"Partner {pid!r}'s share needs whole numerator and positive denominator.",
                    "Enter a whole numerator of zero or more and a positive denominator.")
        out[pid] = Fraction(share["numerator"], share["denominator"])
    if sum(out.values()) != 1:
        _refuse("Shares", "The partners' shares must add up to 1.",
                "Correct the partner shares so they add up to 1.")
    return out


def split_amount(amount, fractions):
    """Split a signed cent amount by fractions, exact to the cent (largest remainders)."""
    sign = -1 if amount < ZERO else 1
    cents = int(abs(amount) * 100)
    exact = {pid: Fraction(cents) * f for pid, f in fractions.items()}
    floor = {pid: int(v) for pid, v in exact.items()}
    for pid in sorted(fractions, key=lambda p: (-(exact[p] - floor[p]), p))[:cents - sum(floor.values())]:
        floor[pid] += 1
    return {pid: Decimal(sign * floor[pid]) / 100 for pid in fractions}


# ---------------------------------------------------------------------------
# Part II: Foreign Tax Credit Limitation
# ---------------------------------------------------------------------------

def _part2_line(n_text):
    if not isinstance(n_text, str) or not n_text.isdigit():
        _refuse("Part II", 'A Part II line must be a number string such as "11".',
                'Give the line as a number string such as "11".')
    n = int(n_text)
    if n in P2_RESERVED:
        _refuse("Part II", f"Part II line {n} is reserved for future use on the 2025 Schedule K-2 (Form 8865).",
                "Move the amount off the reserved line.")
    if n not in P2_ENTRY:
        _refuse("Part II", f"Part II line {n} is not an entry line (24, 54 and 55 are figured).",
                "Use an entry line; lines 24, 54 and 55 are figured.")
    return n


def _part2_country(item, n, column):
    code = item.get("country")
    if n not in P2_COUNTRY:
        if code is not None:
            _refuse("Part II", f"Part II line {n} takes no country code.", "Remove the country code from this line.")
        return None
    if not isinstance(code, str) or not _CODE.fullmatch(code) or code == "OC":
        _refuse("Part II", f"Part II line {n} needs a two-letter country code from IRS.gov/CountryCodes "
                           '(not "various" or "OC").',
                "Enter a two-letter country code from IRS.gov/CountryCodes.")
    if column == "a" and code != "US":
        _refuse("Part II", f"Part II line {n}: U.S. source income (column (a)) takes the code US.",
                "Use country code US for U.S. source income.")
    if column in FOREIGN and code in ("US", "XX"):
        _refuse("Part II", f"Part II line {n}: foreign source income (column ({column})) needs the "
                           "foreign country or U.S. territory code.",
                "Enter the foreign country or U.S. territory code.")
    return code


def _part2_row(values):
    out = dict(values)
    out["g"] = sum((values[c] for c in COLUMNS), ZERO)
    return out


def _part2_sum(rows):
    total = dict.fromkeys(COLUMNS, ZERO)
    for row in rows:
        for c in COLUMNS:
            total[c] += row[c]
    return _part2_row(total)


def part2(items, *, category_code=None):
    """Schedule K-2 (Form 8865) Part II from entered items."""
    if not isinstance(items, list):
        _refuse("Part II", "Part II items must be a list.", "Supply the items as a JSON list.")
    cells, review, used_e = {}, [], False
    for item in items:
        if (not isinstance(item, dict) or not {"line", "column", "amount"} <= set(item)
                or set(item) - {"line", "column", "amount", "country", "sic"}):
            _refuse("Part II", "Each Part II item needs line, column and amount (and country or sic).",
                    "Give each item line, column and amount, with only country or sic besides.")
        n = _part2_line(item["line"])
        column = item["column"]
        if column not in COLUMNS:
            _refuse("Part II", "A Part II column must be a, b, c, d, e or f ((g) is figured).",
                    "Set column to a, b, c, d, e or f.")
        amount = _amount(item["amount"], f"Part II line {n} column ({column})", str(n))
        code = _part2_country(item, n, column)
        if code == "XX" and column != "f":
            _refuse("Part II column (f)", "Code XX goes only in column (f), for income the partner sources.",
                    "Use code XX only in column (f).")
        if n in P2_SIC:
            sic = item.get("sic")
            if not isinstance(sic, str) or not _SIC.fullmatch(sic):
                _refuse("Part II line 32", "Line 32 (R&E expenses) rows need the SIC code.",
                        "Enter the SIC code for the R&E expense row.")
            key = sic
        else:
            if "sic" in item:
                _refuse("Part II", f"Part II line {n} takes no SIC code.", "Remove the SIC code from this line.")
            key = code
        if column == "e":
            used_e = True
        row = cells.setdefault(n, {}).setdefault(key, dict.fromkeys(COLUMNS, ZERO))
        row[column] += amount
    if used_e and (not isinstance(category_code, str) or not category_code.strip()):
        _refuse("Part II column (e)", "Column (e) amounts need the category code printed in its header.",
                "Enter the category code printed in the column (e) header.")
    if category_code is not None and not used_e:
        _refuse("Part II column (e)", "A column (e) category code is given but column (e) is empty.",
                "Remove the category code, or enter the column (e) amounts.")
    lines = {}
    for n in sorted(cells):
        rows = cells[n]
        entry = {"total": _part2_sum(rows.values())}
        if n in P2_COUNTRY or n in P2_SIC:
            label = "sic" if n in P2_SIC else "country"
            entry["rows"] = [dict(_part2_row(rows[k]), **{label: k}) for k in sorted(rows)]
            if len(rows) > 3:
                review.append(f"Line {n} has {len(rows)} rows; rows past C go on an attached schedule "
                              "in the Part II format.")
        lines[str(n)] = entry
    by_country = {}
    for n in P2_COUNTRY & set(cells):
        for code, values in cells[n].items():
            acc = by_country.setdefault(code, dict.fromkeys(COLUMNS, ZERO))
            for c in COLUMNS:
                acc[c] += values[c]
    line24 = {"total": _part2_sum([lines[str(n)]["total"] for n in sorted(P2_ENTRY & set(cells))
                                   if n < 24]),
              "rows": [dict(_part2_row(by_country[k]), country=k) for k in sorted(by_country)]}
    if len(by_country) > 3:
        review.append(f"Line 24 combines {len(by_country)} countries; rows past C go on an attached schedule.")
    untracked = [n for n in sorted(P2_TOTAL_ONLY) if str(n) in lines]
    if untracked:
        review.append("Lines " + ", ".join(map(str, untracked)) + " carry no country, so line 24's country "
                      "rows don't include them; line 24's total does.")
    line54 = _part2_sum([lines[str(n)]["total"] for n in sorted(P2_DEDUCTIONS & set(cells))])
    line55 = {c: line24["total"][c] - line54[c] for c in COLUMNS + ("g",)}
    lines["24"], lines["54"], lines["55"] = line24, {"total": line54}, {"total": line55}
    return {"lines": lines, "category_code": category_code, "review": review,
            "source": "2025 Schedule K-2 (Form 8865) Part II; i8865k23 (2025) pages 9-13"}


def part2_k3(items, shares, *, category_code=None, special=None):
    """Schedule K-2 Part II and each partner's Schedule K-3 Part II."""
    base = _fractions(shares)
    special = special or {}
    if not isinstance(special, dict):
        _refuse("Part II", "special must map a line to the partners' shares for that line.",
                "Supply special as a map from line to partner shares.")
    by_line = {}
    for line, s in special.items():
        f = _fractions(s)
        if set(f) != set(base):
            _refuse("Part II", f"The special allocation for line {line} must list the same partners.",
                    "List the same partners as the base shares.")
        by_line[str(_part2_line(line))] = f
    k2 = part2(items, category_code=category_code)
    per = {pid: [] for pid in base}
    for item in items:
        f = by_line.get(str(int(item["line"])), base)
        for pid, amt in split_amount(_amount(item["amount"], "Part II item", str(item["line"])), f).items():
            per[pid].append(dict(item, amount=str(amt)))
    k3 = {pid: part2(rows, category_code=category_code) for pid, rows in per.items()}
    for key in ("24", "54", "55"):
        for c in COLUMNS + ("g",):
            if sum(k3[pid]["lines"][key]["total"][c] for pid in k3) != k2["lines"][key]["total"][c]:
                _refuse("Part II", f"The Schedules K-3 don't add up to Schedule K-2 line {key} column ({c}).",
                        "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part III: Other Information for Preparation of Form 1116 or 1118
# ---------------------------------------------------------------------------

def _section1_rows(label, rows, max_rows):
    if not isinstance(rows, list) or len(rows) > max_rows:
        _refuse("Part III Section 1", f"{label} allows at most {max_rows} SIC rows.",
                f"Enter at most {max_rows} SIC rows on {label}.")
    seen, out = set(), []
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"sic", "columns"}:
            _refuse("Part III Section 1", f"{label}: each row needs sic and columns (a) through (f).",
                    "Give each row a SIC code and amounts for columns (a) through (f).")
        sic = row["sic"]
        if not isinstance(sic, str) or not _SIC.fullmatch(sic):
            _refuse("Part III Section 1", f"{label}: SIC code must be a two- to four-digit code.",
                    "Enter the SIC code for the row.")
        if sic in seen:
            _refuse("Part III Section 1", f"{label}: SIC code {sic} is listed twice.",
                    "List each SIC code once per line.")
        seen.add(sic)
        cols = row["columns"]
        if not isinstance(cols, dict) or set(cols) != set(COLUMNS):
            _refuse("Part III Section 1", f"{label} {sic}: enter columns (a) through (f).",
                    "Supply every column (a) through (f) for the row.")
        vals = {c: _amount(cols[c], f"Part III Section 1 {label} {sic} ({c})", "1", nonneg=True)
                for c in COLUMNS}
        vals["g"] = sum((vals[c] for c in COLUMNS), ZERO)
        out.append({"sic": sic, "columns": vals})
    return out


def _section1_total(rows):
    vals = {c: sum((r["columns"][c] for r in rows), ZERO) for c in COLUMNS}
    vals["g"] = sum((vals[c] for c in COLUMNS), ZERO)
    return vals


def part3_section1(*, gross_receipts, rd_us, rd_foreign, part2_line32_total, reviewed):
    """Schedule K-2 (Form 8865) Part III Section 1 (R&E expense apportionment factors)."""
    if reviewed is not True:
        _refuse("Part III Section 1", "Part III Section 1 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    line1 = _section1_rows("line 1", gross_receipts, 6)
    a = _section1_rows("line 2A", rd_us, 3)
    b = _section1_rows("line 2B", rd_foreign, 3)
    ta, tb = _section1_total(a), _section1_total(b)
    line2_total = ta["g"] + tb["g"]
    target = _amount(part2_line32_total, "Part II line 32 total", "2", nonneg=True)
    if line2_total != target:
        _refuse("Part III Section 1", "Part III Section 1 line 2 (A and B) must add up to the Part II line 32 total.",
                "Correct the Section 1 line 2 amounts or Part II line 32 so they agree.")
    return {"line1_rows": line1, "line2A_rows": a, "line2B_rows": b,
            "line1_by_column": _section1_total(line1), "line2A_by_column": ta,
            "line2B_by_column": tb, "line2_total": line2_total,
            "source": "2025 Schedule K-2 (Form 8865) Part III Section 1; i8865k23 (2025) pages 14-15"}


def part3_section1_k3(inputs, shares, *, k2_line32_total, line32_by_partner):
    """Every partner's Schedule K-3 Part III Section 1; line 2 ties to that K-3's Part II line 32."""
    base = _fractions(shares)
    if not isinstance(inputs, dict) or set(inputs) != {"gross_receipts", "rd_us", "rd_foreign"}:
        _refuse("Part III Section 1", "K-3 Section 1 inputs need gross_receipts, rd_us and rd_foreign.",
                "Supply the three row lists.")
    if not isinstance(line32_by_partner, dict) or set(line32_by_partner) != set(base):
        _refuse("Part III Section 1", "K-3 Section 1 needs the Schedule K-3 Part II line 32 total for every partner.",
                "Include Part II inputs with Part III Section 1 so the K-3 line 32 tie can be checked.")
    k2 = part3_section1(**inputs, part2_line32_total=k2_line32_total, reviewed=True)

    def split_rows(rows):
        out = {pid: [] for pid in base}
        for row in rows:
            parts = {c: split_amount(_amount(row["columns"][c], "row", "1"), base) for c in COLUMNS}
            for pid in base:
                out[pid].append({"sic": row["sic"], "columns": {c: str(parts[c][pid]) for c in COLUMNS}})
        return out
    per = {pid: {} for pid in base}
    for key in ("gross_receipts", "rd_us", "rd_foreign"):
        split = split_rows(inputs[key])
        for pid in base:
            per[pid][key] = split[pid]
    k3 = {pid: part3_section1(part2_line32_total=line32_by_partner[pid], reviewed=True, **per[pid])
          for pid in base}
    for pid in base:
        if k3[pid]["line2_total"] != _amount(line32_by_partner[pid], "K-3 line 32 total", "2", nonneg=True):
            _refuse("Part III Section 1", f"The Schedule K-3 for {pid} Section 1 line 2 does not add up to its "
                                           "Schedule K-3 Part II line 32.",
                    "Review the partner shares so each K-3 ties to its own Part II line 32.")
    return {"k2": k2, "k3": k3}


S2_INPUTS = ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")
S2_COLUMNS = ("a", "b", "c", "d", "e", "f")


def part3_section2(*, columns, reviewed):
    """Schedule K-2 (Form 8865) Part III Section 2 (interest expense apportionment factors)."""
    if reviewed is not True:
        _refuse("Part III Section 2", "Part III Section 2 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(columns, dict) or set(columns) != set(S2_COLUMNS):
        _refuse("Part III Section 2", "Section 2 needs columns (a) through (f).",
                "Supply columns a, b, c, d, e and f.")
    out = {}
    for col in S2_COLUMNS:
        vals = columns[col]
        if not isinstance(vals, dict) or set(vals) != set(S2_INPUTS):
            _refuse("1", f"Section 2 ({col}): enter lines 1-5, 6b-6d, 7 and 8.",
                    "Supply every listed line for the column.")
        a = {}
        for k in S2_INPUTS:
            a[k] = _amount(vals[k], f"Section 2 ({col}) line {k}", k, nonneg=(k != "2"))
        l6a = a["1"] + a["2"] - (a["3"] + a["4"] + a["5"])
        if l6a < ZERO:
            _refuse("6a", f"Section 2 ({col}) line 6a is negative.", "Increase lines 1-2 or reduce lines 3-5.")
        for k in ("6b", "6c", "6d"):
            if a[k] > l6a:
                _refuse("6a", f"Section 2 ({col}) line {k} is more than line 6a.", f"Reduce line {k} to no more than line 6a.")
        a["6a"] = l6a
        out[col] = a
    out["g"] = {k: sum((out[c][k] for c in S2_COLUMNS), ZERO) for k in S2_INPUTS + ("6a",)}
    for k in ("6b", "6c", "6d"):
        if out["g"][k] > out["g"]["6a"]:
            _refuse("6a", f"Section 2 total column line {k} is more than line 6a.", f"Reduce line {k} in the columns.")
    return {"columns": out, "total": dict(out["g"]),
            "source": "2025 Schedule K-2 (Form 8865) Part III Section 2; i8865k23 (2025) pages 15-16"}


def part3_section2_k3(inputs, shares):
    """Every partner's Schedule K-3 Part III Section 2."""
    if not isinstance(inputs, dict) or set(inputs) != {"columns"}:
        _refuse("Part III Section 2", "K-3 Section 2 inputs need columns {a..f: {line: amount}}.",
                "Supply the columns mapping.")
    base = _fractions(shares)
    k2 = part3_section2(columns=inputs["columns"], reviewed=True)
    per = {pid: {"columns": {c: {} for c in S2_COLUMNS}} for pid in base}
    for col in S2_COLUMNS:
        for line in S2_INPUTS:
            parts = split_amount(_amount(inputs["columns"][col][line], "Section 2 line", line), base)
            for pid in base:
                per[pid]["columns"][col][line] = str(parts[pid])
    k3 = {pid: part3_section2(columns=per[pid]["columns"], reviewed=True) for pid in base}
    for col in S2_COLUMNS + ("g",):
        got = sum(k3[pid]["columns"][col]["6a"] if col != "g" else k3[pid]["total"]["6a"] for pid in k3)
        want = k2["columns"][col]["6a"] if col != "g" else k2["total"]["6a"]
        if got != want:
            _refuse("6a", f"The Schedules K-3 Section 2 line 6a column ({col}) don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


def part3_section3(*, columns, reviewed):
    """Schedule K-2 (Form 8865) Part III Section 3 (FDII apportionment factors)."""
    if reviewed is not True:
        _refuse("Part III Section 3", "Part III Section 3 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    in_cols = ("a", "b", "c", "d", "e")
    lines = ("1", "2", "3", "4")
    if not isinstance(columns, dict) or set(columns) != set(in_cols):
        _refuse("Part III Section 3", "Section 3 needs columns (a) through (e).",
                "Supply columns a, b, c, d and e.")
    out = {}
    for col in in_cols:
        vals = columns[col]
        if not isinstance(vals, dict) or set(vals) != set(lines):
            _refuse("1", f"Section 3 ({col}): enter lines 1 through 4.", "Supply every listed line.")
        out[col] = {k: _amount(vals[k], f"Section 3 ({col}) line {k}", k, nonneg=True) for k in lines}
    out["f"] = {k: sum((out[c][k] for c in in_cols), ZERO) for k in lines}
    return {"columns": out, "total": dict(out["f"]),
            "source": "2025 Schedule K-2 (Form 8865) Part III Section 3; i8865k23 (2025) page 16"}


def part3_section3_k3(inputs, shares):
    """Every partner's Schedule K-3 Part III Section 3."""
    if not isinstance(inputs, dict) or set(inputs) != {"columns"}:
        _refuse("Part III Section 3", "K-3 Section 3 inputs need columns {a..e: {line: amount}}.",
                "Supply the columns mapping.")
    base = _fractions(shares)
    k2 = part3_section3(columns=inputs["columns"], reviewed=True)
    in_cols = ("a", "b", "c", "d", "e")
    lines = ("1", "2", "3", "4")
    per = {pid: {"columns": {c: {} for c in in_cols}} for pid in base}
    for col in in_cols:
        for line in lines:
            parts = split_amount(_amount(inputs["columns"][col][line], "Section 3 line", line), base)
            for pid in base:
                per[pid]["columns"][col][line] = str(parts[pid])
    k3 = {pid: part3_section3(columns=per[pid]["columns"], reviewed=True) for pid in base}
    for col in in_cols + ("f",):
        got = sum(k3[pid]["columns"][col]["1"] if col != "f" else k3[pid]["total"]["1"] for pid in k3)
        want = k2["columns"][col]["1"] if col != "f" else k2["total"]["1"]
        if got != want:
            _refuse("Part III Section 3", f"The Schedules K-3 Section 3 totals don't add up to Schedule K-2 column ({col}).",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


def _tax_cells(given, what):
    if not isinstance(given, dict) or not given or set(given) - set(TAX_CELLS):
        _refuse("1", f"{what} needs amounts under: " + ", ".join(TAX_CELLS) + ".",
                f"Supply every listed amount column for {what}.")
    row = dict.fromkeys(TAX_CELLS, ZERO)
    for k, v in given.items():
        row[k] = _amount(v, f"{what} {k}", "1")
    row["g"] = sum((row[k] for k in TAX_CELLS), ZERO)
    return row


def _tax_country(code, what):
    if not isinstance(code, str) or not _CODE.fullmatch(code) or code in ("OC", "XX"):
        _refuse("1", f"{what} needs a two-letter country code from IRS.gov/CountryCodes "
                      '(not "various" or "OC").',
                f"Enter a two-letter country code for {what}.")
    return code


def part3_section4(q, *, category_code=None):
    """Schedule K-2 (Form 8865) Part III Section 4 (foreign taxes)."""
    if (not isinstance(q, dict) or not {"method", "line1"} <= set(q)
            or set(q) - {"method", "line1", "line2", "line3"}):
        _refuse("1", "Part III Section 4 needs method and line1 (and may give line2, line3).",
                "Supply method (paid or accrued) and line1 rows.")
    if q["method"] not in ("paid", "accrued"):
        _refuse("1", "Check one box on line 1: paid (cash method) or accrued (accrual method).",
                "Set method to paid or accrued.")
    if not isinstance(q["line1"], list) or not q["line1"]:
        _refuse("1", "Section 4 is completed only when creditable foreign taxes are paid or accrued; "
                     "line1 needs at least one row.",
                "Add a line 1 row, or omit Section 4 when there are no creditable foreign taxes.")
    review, seen, rows = [], set(), []
    for r in q["line1"]:
        if not isinstance(r, dict) or set(r) != {"country", "type", "amounts"}:
            _refuse("1", "Each line 1 row needs country, type and amounts.",
                    "Give each row country, type and amounts.")
        code = _tax_country(r["country"], "Line 1")
        if r["type"] not in TAX_TYPES:
            _refuse("1", "Line 1 type of tax must be one of " + ", ".join(sorted(TAX_TYPES)) + ".",
                    "Choose a tax type this message lists.")
        if (code, r["type"]) in seen:
            _refuse("1", f"Line 1 lists {code} {r['type']} twice; give one row per country and type.",
                    "Combine the amounts into one row per country and type.")
        seen.add((code, r["type"]))
        row = _tax_cells(r["amounts"], f"Line 1 {code} {r['type']}")
        if any(row[k] < ZERO for k in TAX_CELLS):
            _refuse("1", "Line 1 taxes paid or accrued can't be negative; report changes on line 3.",
                    "Enter zero or more on line 1 and report changes on line 3.")
        rows.append(dict(row, country=code, type=r["type"]))
    rows.sort(key=lambda x: (x["country"], x["type"]))
    if len(rows) > 6:
        review.append(f"Line 1 has {len(rows)} rows; rows past F go on an attached statement.")
    line2 = {}
    for k, v in (q.get("line2") or {}).items():
        if k not in TAX_REDUCTIONS:
            _refuse("2", "Line 2 rows are A, C, D, E, F and G (B is reserved).",
                    "Use rows A, C, D, E, F or G.")
        row = _tax_cells(v, f"Line 2{k}")
        if any(row[c] > ZERO for c in TAX_CELLS):
            _refuse("2", "Line 2 reductions are entered as negative numbers.",
                    "Enter reductions as negative numbers.")
        line2[k] = row
    if "G" in line2:
        review.append("Line 2G (other reductions) needs an attached statement giving the reason.")
    line3 = []
    for r in q.get("line3") or []:
        if (not isinstance(r, dict)
                or set(r) != {"country", "related_year", "date_paid", "contested", "aar_filed", "amounts"}):
            _refuse("3", "Each line 3 row needs country, related_year, date_paid, contested, aar_filed and amounts.",
                    "Give each row all six listed fields.")
        code = _tax_country(r["country"], "Line 3")
        if not isinstance(r["related_year"], str) or not re.fullmatch(r"\d{4}", r["related_year"]):
            _refuse("3", "Line 3 related tax year must be a four-digit year.", "Enter a four-digit related tax year.")
        if not isinstance(r["date_paid"], str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["date_paid"]):
            _refuse("3", "Line 3 date tax paid must be YYYY-MM-DD.", "Enter the date paid as YYYY-MM-DD.")
        if not isinstance(r["contested"], bool) or not isinstance(r["aar_filed"], bool):
            _refuse("3", "Line 3 contested and aar_filed must be true or false.",
                    "Set contested and aar_filed to true or false.")
        if r["aar_filed"]:
            review.append(f"The {code} {r['related_year']} redetermination is left off line 3 because an AAR "
                          "is filed (or will be timely filed) for it.")
            continue
        row = _tax_cells(r["amounts"], f"Line 3 {code}")
        line3.append(dict(row, country=code, related_year=r["related_year"], date_paid=r["date_paid"],
                          contested=r["contested"]))
        if r["contested"]:
            review.append(f"The contested {code} tax needs the statement for Form 7204 and Schedule L (Form 1118) "
                          "or Schedule C (Form 1116).")
    if len(line3) > 3:
        review.append(f"Line 3 has {len(line3)} rows; rows past C go on an attached statement.")
    if line3:
        review.append("Line 3 redeterminations need the Schedule L (Form 1118) or Schedule C (Form 1116) "
                      "Parts I and II statement.")
    uses_f = any(row["f"] != ZERO for row in rows + list(line2.values()) + line3)
    if uses_f and (not isinstance(category_code, str) or not category_code.strip()):
        _refuse("1", "Column (f) amounts need the category code printed in its header.",
                "Enter the category code printed in the column (f) header.")

    def total(rs):
        out = dict.fromkeys(TAX_CELLS + ("g",), ZERO)
        for r in rs:
            for c in out:
                out[c] += r[c]
        return out

    review.append("Attach the statement of dates paid or accrued and exchange rates for lines 1 through 3 (Part I boxes 3 and 4).")
    return {"method": q["method"], "line1": {"rows": rows, "total": total(rows)},
            "line2": {"rows": line2, "total": total(line2.values())},
            "line3": {"rows": line3, "total": total(line3)}, "category_code": category_code,
            "review": review,
            "source": "2025 Schedule K-2 (Form 8865) Part III Section 4; i8865k23 (2025) pages 17-18"}


def part3_section4_k3(q, shares, *, category_code=None):
    """Every partner's Schedule K-3 Part III Section 4."""
    base = _fractions(shares)
    k2 = part3_section4(q, category_code=category_code)
    per = {pid: {"method": q["method"], "line1": [], "line2": {}, "line3": []} for pid in base}

    def cut(amounts):
        out = {pid: {} for pid in base}
        for k, v in amounts.items():
            for pid, a in split_amount(_amount(v, "Section 4 tax amount", "1"), base).items():
                out[pid][k] = str(a)
        return out

    for r in q["line1"]:
        for pid, a in cut(r["amounts"]).items():
            per[pid]["line1"].append(dict(r, amounts=a))
    for k, v in (q.get("line2") or {}).items():
        for pid, a in cut(v).items():
            per[pid]["line2"][k] = a
    for r in q.get("line3") or []:
        for pid, a in cut(r["amounts"]).items():
            per[pid]["line3"].append(dict(r, amounts=a))
    k3 = {pid: part3_section4(v, category_code=category_code) for pid, v in per.items()}
    for line in ("line1", "line2", "line3"):
        if sum(k3[pid][line]["total"]["g"] for pid in k3) != k2[line]["total"]["g"]:
            _refuse("Part III Section 4", f"The Schedules K-3 Section 4 {line} don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


S5_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")


def part3_section5(*, lines, reviewed):
    """Schedule K-2 (Form 8865) Part III Section 5 (other tax information; 743(b) adjustments)."""
    if reviewed is not True:
        _refuse("Part III Section 5", "Part III Section 5 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(lines, dict) or not lines or set(lines) - {"1", "2", "3", "4"}:
        _refuse("1", "Part III Section 5 lines are 1 through 4.", "Supply lines 1-4 (enter 0.00 if none).")
    out, review = {}, []
    for line in ("1", "2", "3", "4"):
        row = lines.get(line)
        if line in ("3", "4"):
            row = row if row is not None else {c: "0.00" for c in S5_COLUMNS}
            if not isinstance(row, dict) or set(row) != set(S5_COLUMNS):
                _refuse(line, f"Section 5 line {line} needs columns (a) through (g).",
                        "Supply every column (a) through (g).")
            vals = {c: _amount(row[c], f"Section 5 line {line} ({c})", line, nonneg=True) for c in S5_COLUMNS}
            if any(v != ZERO for v in vals.values()):
                _refuse(line, f"Section 5 line {line} is reserved for future use; enter 0.",
                        f"Enter 0.00 in columns (a)-(g) on line {line}.")
        else:
            if not isinstance(row, dict) or set(row) != set(S5_COLUMNS):
                _refuse(line, f"Section 5 line {line} needs columns (a) through (g).",
                        "Supply every column (a) through (g).")
            vals = {c: _amount(row[c], f"Section 5 line {line} ({c})", line, nonneg=True) for c in S5_COLUMNS}
        vals["h"] = sum((vals[c] for c in S5_COLUMNS), ZERO)
        out[line] = vals
    review.append("Line 1 and line 2 are entered as positive magnitudes of the section 743(b) adjustments; the "
                  "negative line 2 adjustment is described by its line label.")
    return {"lines": out, "review": review,
            "source": "2025 Schedule K-2 (Form 8865) Part III Section 5; i8865k23 (2025) page 18"}


def part3_section5_k3(inputs, shares):
    """Every partner's Schedule K-3 Part III Section 5."""
    if not isinstance(inputs, dict) or set(inputs) != {"lines"}:
        _refuse("Part III Section 5", "K-3 Section 5 inputs need lines {1..4: {a..g: amount}}.",
                "Supply the lines mapping.")
    base = _fractions(shares)
    k2 = part3_section5(lines=inputs["lines"], reviewed=True)
    per = {pid: {"lines": {}} for pid in base}
    for line in ("1", "2", "3", "4"):
        for c in S5_COLUMNS:
            parts = split_amount(_amount(inputs["lines"].get(line, {}).get(c, "0.00"),
                                         f"Section 5 line {line} ({c})", line), base)
            for pid in base:
                per[pid]["lines"].setdefault(line, {})[c] = str(parts[pid])
    k3 = {pid: part3_section5(lines=per[pid]["lines"], reviewed=True) for pid in base}
    for line in ("1", "2"):
        if sum(k3[pid]["lines"][line]["h"] for pid in k3) != k2["lines"][line]["h"]:
            _refuse("Part III Section 5", f"The Schedules K-3 Section 5 line {line} column (h) don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part IV: FDII (Form 8993 information)
# ---------------------------------------------------------------------------

_P4S1_LINES = ("1", "2a", "2b", "2c", "3a", "3b", "4", "5", "6", "7", "8")
_P4S1_SIGNED = {"1", "3a", "3b", "5", "6", "7"}
_P4S1_NONNEG = {"2a", "2b", "2c", "4", "8"}


def part4_section1(*, lines, reviewed):
    """Schedule K-2 (Form 8865) Part IV Section 1 (DEI and QBAI, lines 1-8)."""
    if reviewed is not True:
        _refuse("Part IV Section 1", "Part IV Section 1 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(lines, dict) or set(lines) != set(_P4S1_LINES):
        _refuse("1", "Part IV Section 1 needs lines 1, 2a, 2b, 2c, 3a, 3b, 4, 5, 6, 7 and 8 (enter 0.00 if none).",
                "Supply every Section 1 line.")
    out = {}
    for line in _P4S1_LINES:
        out[line] = _amount(lines[line], f"Part IV Section 1 line {line}", line,
                            nonneg=line in _P4S1_NONNEG)
    return out


def part4_section2(*, lines, reviewed):
    """Schedule K-2 (Form 8865) Part IV Section 2 (FDDEI, lines 9-12); d = a + b + c."""
    if reviewed is not True:
        _refuse("Part IV Section 2", "Part IV Section 2 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(lines, dict) or set(lines) != {"9", "10", "11", "12"}:
        _refuse("9", "Part IV Section 2 needs lines 9, 10, 11 and 12.",
                "Supply lines 9-12.")
    out = {}
    for line in ("9", "10", "11"):
        row = lines[line]
        if not isinstance(row, dict) or set(row) != {"a", "b", "c"}:
            _refuse(line, f"Part IV Section 2 line {line}: enter columns (a), (b) and (c).",
                    "Supply columns a, b and c.")
        cells = {c: _amount(row[c], f"Part IV Section 2 line {line} ({c})", line, nonneg=True) for c in ("a", "b", "c")}
        out[line] = {**cells, "d": cells["a"] + cells["b"] + cells["c"]}
    row = lines["12"]
    if not isinstance(row, dict) or set(row) != {"d"}:
        _refuse("12", "Part IV Section 2 line 12: enter column (d) only.", "Supply column d only.")
    out["12"] = {"d": _amount(row["d"], "Part IV Section 2 line 12 (d)", "12", nonneg=True)}
    return out


_P4S3_14 = ("14A", "14B", "14C", "14D", "14E")
_P4S3_COLS = ("a", "b", "c")


def _p4_sic(row, label, *, columns, present):
    code = row.get("sic")
    if code is None or code == "":
        if present:
            _refuse("see message", f"Part IV Section 3 {label} has an amount and needs a three-digit SIC code.",
                    "Enter the three-digit SIC code.")
        return ""
    code = str(code).strip()
    if not _SIC3.fullmatch(code):
        _refuse("see message", f"Part IV Section 3 {label}: SIC code must be three digits.",
                "Enter a three-digit SIC code.")
    return code


def part4_section3(*, lines, reviewed):
    """Schedule K-2 (Form 8865) Part IV Section 3 (interest and R&E apportionment, lines 13-16)."""
    if reviewed is not True:
        _refuse("Part IV Section 3", "Part IV Section 3 requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    expected = {"13A", "13B", "13C", "14A", "14B", "14C", "14D", "14E",
                "15A", "15B", "15C", "16A", "16B", "16C"}
    if not isinstance(lines, dict) or set(lines) != expected:
        _refuse("13", "Part IV Section 3 needs lines 13A-13C, 14A-14F, 15A-15C and 16A-16C (enter 0.00 if none).",
                "Supply every Section 3 line.")
    out = {}
    for row in ("13A", "13B"):
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != set(_P4S3_COLS):
            _refuse(row, f"Part IV Section 3 line {row}: enter columns (a), (b) and (c).", "Supply columns a, b and c.")
        out[row] = {c: _amount(cells[c], f"Part IV Section 3 line {row} ({c})", row, nonneg=True) for c in _P4S3_COLS}
    cells = lines["13C"]
    if not isinstance(cells, dict) or set(cells) != {"c"}:
        _refuse("13C", "Part IV Section 3 line 13C: enter column (c) only.", "Supply column c only.")
    out["13C"] = {"c": _amount(cells["c"], "Part IV Section 3 line 13C (c)", "13C", nonneg=True)}
    for row in _P4S3_14:
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != set(_P4S3_COLS):
            _refuse(row, f"Part IV Section 3 line {row}: enter columns (a), (b) and (c).", "Supply columns a, b and c.")
        out[row] = {c: _amount(cells[c], f"Part IV Section 3 line {row} ({c})", row, nonneg=(row != "14B"))
                    for c in _P4S3_COLS}
    out["14F"] = {}
    for c in _P4S3_COLS:
        val = (out["14A"][c] + out["14B"][c]) - (out["14C"][c] + out["14D"][c] + out["14E"][c])
        if val < ZERO:
            _refuse("14F", f"Part IV Section 3 line 14F ({c}) is below zero.", "Check lines 14A-14E.")
        out["14F"][c] = val
    for row in ("15A", "15B", "15C"):
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != {"sic", "a", "b", "c"}:
            _refuse("see message", f"Part IV Section 3 line {row}: enter SIC code and columns (a), (b), (c).",
                    "Supply the SIC code and columns a, b and c.")
        amounts = {c: _amount(cells[c], f"Part IV Section 3 line {row} ({c})", "see message", nonneg=True)
                   for c in _P4S3_COLS}
        out[row] = {"sic": _p4_sic(cells, f"line {row}", columns=_P4S3_COLS,
                                   present=any(v != ZERO for v in amounts.values())), **amounts}
    for row in ("16A", "16B", "16C"):
        cells = lines[row]
        if not isinstance(cells, dict) or set(cells) != {"sic", "amount"}:
            _refuse("see message", f"Part IV Section 3 line {row}: enter SIC code and amount.",
                    "Supply the SIC code and amount.")
        amount = _amount(cells["amount"], f"Part IV Section 3 line {row}", "see message", nonneg=True)
        out[row] = {"sic": _p4_sic(cells, f"line {row}", columns=(), present=amount != ZERO), "amount": amount}
    return out


def _part4_lines_split(lines, base, splitter):
    return {pid: splitter(lines, base)[pid] for pid in base}


def _split_p4_section1(lines, base):
    out = {pid: {} for pid in base}
    for line in _P4S1_LINES:
        parts = split_amount(_amount(lines[line], f"Part IV Section 1 line {line}", line), base)
        for pid in base:
            out[pid][line] = str(parts[pid])
    return out


def _split_p4_section2(lines, base):
    out = {pid: {"9": {}, "10": {}, "11": {}, "12": {}} for pid in base}
    for line in ("9", "10", "11"):
        for c in ("a", "b", "c"):
            parts = split_amount(_amount(lines[line][c], f"Part IV Section 2 line {line} ({c})", line), base)
            for pid in base:
                out[pid][line][c] = str(parts[pid])
    parts = split_amount(_amount(lines["12"]["d"], "Part IV Section 2 line 12 (d)", "12"), base)
    for pid in base:
        out[pid]["12"]["d"] = str(parts[pid])
    return out


def _split_p4_section3(lines, base):
    out = {pid: {k: {} for k in ("13A", "13B", "13C", "14A", "14B", "14C", "14D", "14E", "14F",
                                 "15A", "15B", "15C", "16A", "16B", "16C")} for pid in base}
    for row in ("13A", "13B", "14A", "14B", "14C", "14D", "14E"):
        for c in _P4S3_COLS:
            parts = split_amount(_amount(lines[row][c], f"Part IV Section 3 line {row} ({c})", row), base)
            for pid in base:
                out[pid][row][c] = str(parts[pid])
    parts = split_amount(_amount(lines["13C"]["c"], "Part IV Section 3 line 13C (c)", "13C"), base)
    for pid in base:
        out[pid]["13C"]["c"] = str(parts[pid])
    for row in ("15A", "15B", "15C"):
        for pid in base:
            out[pid][row]["sic"] = lines[row]["sic"]
        for c in _P4S3_COLS:
            parts = split_amount(_amount(lines[row][c], f"Part IV Section 3 line {row} ({c})", row), base)
            for pid in base:
                out[pid][row][c] = str(parts[pid])
    for row in ("16A", "16B", "16C"):
        parts = split_amount(_amount(lines[row]["amount"], f"Part IV Section 3 line {row}", row), base)
        for pid in base:
            out[pid][row] = {"sic": lines[row]["sic"], "amount": str(parts[pid])}
    return out


# ---------------------------------------------------------------------------
# Part V: Distributions From Foreign Corporations to Partnership
# ---------------------------------------------------------------------------

_DIST_KEYS = {"name", "id", "date", "currency", "e", "f", "g", "j_qualified"}


def part5_distributions(rows, *, reviewed):
    """Schedule K-2 (Form 8865) Part V: distributions from foreign corporations (rows A-O)."""
    if reviewed is not True:
        _refuse("Part V", "Part V requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(rows, list) or not rows or len(rows) > 15:
        _refuse("Part V", "Part V takes 1 to 15 rows (the form's rows A-O); attach a statement for more.",
                "Supply 1 to 15 rows and attach a statement for more.")
    out, total_h, total_i = [], ZERO, ZERO
    for n, row in enumerate(rows, start=1):
        label = f"Part V row {n}"
        if not isinstance(row, dict) or set(row) != _DIST_KEYS:
            _refuse("Part V", f"{label} needs exactly name, id, date, currency, e, f, g and j_qualified.",
                    "Supply exactly the listed fields for the row.")
        name = _text(row["name"], f"{label} column (a) name", "a")
        ident = _text(row["id"], f"{label} column (b) EIN or reference ID", "b")
        if ident.upper() in _PLACEHOLDERS:
            _refuse("b", f"{label} column (b) cannot be {ident!r}; enter the EIN or reference ID number.",
                    "Enter the EIN or reference ID number.")
        date = row["date"]
        if not isinstance(date, str) or not re.fullmatch(r"\d{8}", date):
            _refuse("c", f"{label} column (c) date of distribution must use YYYYMMDD.", "Enter the date as YYYYMMDD.")
        try:
            when = _dt.datetime.strptime(date, "%Y%m%d").date()
        except ValueError:
            _refuse("c", f"{label} column (c) is not a real calendar date.", "Enter a real date as YYYYMMDD.")
        currency = row["currency"]
        if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
            _refuse("d", f"{label} column (d) needs a three-letter uppercase ISO 4217 currency code.",
                    "Enter a three-letter uppercase ISO 4217 currency code.")
        e = _amount(row["e"], f"{label} column (e)", "e", nonneg=True)
        f = _amount(row["f"], f"{label} column (f)", "f", nonneg=True)
        if f > e:
            _refuse("f", f"{label} column (f) E&P distribution cannot exceed column (e).",
                    "Lower column (f) to no more than column (e).")
        g = row["g"]
        if not isinstance(g, str):
            _refuse("g", f"{label} column (g) spot rate must be an exact decimal string.",
                    "Enter the spot rate as a decimal string with at most 8 decimals.")
        try:
            rate = Decimal(g)
        except Exception:
            _refuse("g", f"{label} column (g) spot rate must be an exact decimal string.",
                    "Enter the spot rate as a decimal string with at most 8 decimals.")
        if not rate.is_finite() or rate <= 0 or -rate.as_tuple().exponent > 8:
            _refuse("g", f"{label} column (g) spot rate must be above zero with at most 8 decimal places.",
                    "Enter a positive spot rate with at most 8 decimal places.")
        if not isinstance(row["j_qualified"], bool):
            _refuse("j", f"{label} column (j) needs an explicit yes/no for a qualified foreign corporation.",
                    "Answer yes or no for qualified foreign corporation.")
        h = (e * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        i = (f * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total_h += h
        total_i += i
        out.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident, "date": when,
                    "currency": currency, "e": e, "f": f, "g": rate, "h": h, "i": i,
                    "j_qualified": row["j_qualified"]})
    return {"rows": out, "total_h": total_h, "total_i": total_i, "column_k": ZERO,
            "review": ["Part V is translated at the entered spot rate; the PTEP worksheets and section 986(c) "
                       "gain or loss are not built."],
            "source": "2025 Schedule K-2 (Form 8865) Part V; i8865k23 (2025) pages 18-20"}


def part5_distributions_k3(rows, shares, *, reviewed, pfic_as_to_partner):
    """Every partner's Schedule K-3 Part V from the Part V rows."""
    base = _fractions(shares)
    if not isinstance(pfic_as_to_partner, dict) or set(pfic_as_to_partner) != set(base):
        _refuse("Part V", "K-3 Part V needs a PFIC-as-to-partner yes/no for every partner.",
                "Give a PFIC yes or no answer for every partner.")
    for pid, value in pfic_as_to_partner.items():
        if not isinstance(value, bool):
            _refuse("Part V", f"Partner {pid} needs an explicit yes/no for PFIC-as-to-partner.",
                    "Answer the PFIC question for this partner.")
    k2 = part5_distributions(rows, reviewed=reviewed)
    k3 = {pid: {"rows": [], "total_h": ZERO, "total_i": ZERO,
                "qualified_dividends": ZERO, "ordinary_dividends": ZERO} for pid in base}
    for src in k2["rows"]:
        e_parts = split_amount(src["e"], base)
        f_parts = split_amount(src["f"], base)
        h_parts = split_amount(src["h"], base)
        i_parts = split_amount(src["i"], base)
        for pid in base:
            if f_parts[pid] > e_parts[pid] or i_parts[pid] > h_parts[pid]:
                _refuse("Part V", "The partners' shares of column (f) or (i) exceed column (e) or (h) "
                                  "after cent rounding; review the allocation.",
                        "Review the partner shares and cent rounding.")
            treated_qualified = src["j_qualified"] and not pfic_as_to_partner[pid]
            out = k3[pid]
            out["rows"].append({"row": src["row"], "name": src["name"], "id": src["id"], "date": src["date"],
                                "currency": src["currency"], "e": e_parts[pid], "f": f_parts[pid],
                                "g": src["g"], "h": h_parts[pid], "i": i_parts[pid],
                                "j_qualified": src["j_qualified"],
                                "pfic_as_to_partner": pfic_as_to_partner[pid],
                                "treated_as_qualified": treated_qualified})
            out["total_h"] += h_parts[pid]
            out["total_i"] += i_parts[pid]
            if treated_qualified:
                out["qualified_dividends"] += i_parts[pid]
            else:
                out["ordinary_dividends"] += i_parts[pid]
    for key in ("total_h", "total_i"):
        if sum(k3[pid][key] for pid in base) != k2[key]:
            _refuse("Part V", f"The Schedules K-3 Part V {key} don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part VI: Section 951(a)(1) and 951A inclusions
# ---------------------------------------------------------------------------

_INC_COLUMNS = ("d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n")
_INC_ROW_KEYS = {"name", "id", "tax_year_end", "columns"}


def _inc_date(value, label):
    if type(value).__name__ == "date" and not isinstance(value, _dt.datetime):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"\d{8}", value):
        _refuse("Part VI", f"{label} must use the format YYYYMMDD (or a date).", "Enter the date as YYYYMMDD.")
    try:
        return _dt.datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        _refuse("Part VI", f"{label} is not a real calendar date.", "Enter a real date as YYYYMMDD.")


def part6_inclusions(*, separate_category, us_source, cfcs, reviewed):
    """Schedule K-2 (Form 8865) Part VI: section 951(a)(1) and 951A inclusions."""
    if reviewed is not True:
        _refuse("Part VI", "Part VI requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    category = _text(separate_category, "Part VI line a separate category code", "a")
    if not isinstance(us_source, bool):
        _refuse("b", "Part VI line b needs an explicit yes/no for U.S.-source income.",
                "Answer yes or no for U.S.-source income.")
    if not isinstance(cfcs, list):
        _refuse("1", "Part VI CFC rows must be a list.", "Supply the CFC rows as a list.")
    if len(cfcs) > 11:
        _refuse("Rows A-K", "Part VI has rows A through K (at most 11 CFCs); attach a statement for more.",
                "Enter at most 11 CFCs and attach a statement for more.")
    seen, totals, rows = set(), {c: ZERO for c in _INC_COLUMNS}, []
    for n, row in enumerate(cfcs, start=1):
        label = f"Part VI CFC row {n}"
        if not isinstance(row, dict) or set(row) != _INC_ROW_KEYS:
            _refuse("1", f"{label} needs exactly name, id, tax_year_end and columns.",
                    "Supply exactly name, id, tax_year_end and columns.")
        name = _text(row["name"], f"{label} column (a) name", "a")
        ident = _text(row["id"], f"{label} column (b) EIN or reference ID", "b")
        if ident.upper() in _PLACEHOLDERS:
            _refuse("b", f"{label} column (b) cannot be {ident!r}; enter the EIN or reference ID number.",
                    "Enter the EIN or reference ID number.")
        if (name, ident) in seen:
            _refuse("1", f"{label}: CFC {name} ({ident}) is listed twice.", "List this CFC only once.")
        seen.add((name, ident))
        end = _inc_date(row["tax_year_end"], f"{label} column (c) ending of CFC tax year")
        cells = row["columns"]
        if not isinstance(cells, dict) or set(cells) != set(_INC_COLUMNS):
            _refuse("1", f"{label} needs columns (d) through (n) for {name}.",
                    "Supply columns (d) through (n).")
        vals = {}
        for c in _INC_COLUMNS:
            v = _amount(cells[c], f"{label} CFC {name} column ({c})", c, nonneg=True)
            vals[c] = v
            totals[c] += v
        rows.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident, "tax_year_end": end, **vals})
    return {"separate_category": category, "us_source": us_source, "cfcs": rows, "line1_total": totals,
            "review": ["Part VI amounts are the entered reviewed aggregate shares; the section 951, section 951A "
                       "and section 960 computations from the CFC are not built."],
            "source": "2025 Schedule K-2 (Form 8865) Part VI; i8865k23 (2025) pages 20-21"}


def part6_inclusions_k3(*, separate_category, us_source, cfcs, shares, reviewed):
    """Every partner's Schedule K-3 Part VI from the Schedule K-2 Part VI rows."""
    base = _fractions(shares)
    k2 = part6_inclusions(separate_category=separate_category, us_source=us_source, cfcs=cfcs, reviewed=reviewed)
    k3 = {pid: {"separate_category": k2["separate_category"], "us_source": k2["us_source"],
                "cfcs": [], "line1_total": {c: ZERO for c in _INC_COLUMNS}} for pid in base}
    totals = {pid: {c: ZERO for c in _INC_COLUMNS} for pid in base}
    for src in k2["cfcs"]:
        parts = {c: split_amount(src[c], base) for c in _INC_COLUMNS}
        for pid in base:
            row = {"row": src["row"], "name": src["name"], "id": src["id"], "tax_year_end": src["tax_year_end"]}
            row.update({c: parts[c][pid] for c in _INC_COLUMNS})
            k3[pid]["cfcs"].append(row)
            for c in _INC_COLUMNS:
                totals[pid][c] += parts[c][pid]
                k3[pid]["line1_total"][c] += parts[c][pid]
    for c in _INC_COLUMNS:
        if sum(totals[pid][c] for pid in base) != k2["line1_total"][c]:
            _refuse("Part VI", f"The Schedules K-3 Part VI line 1 column ({c}) don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part VII: PFIC information
# ---------------------------------------------------------------------------

_PFIC_S1_TEXT = ("address", "tax_year_begin", "tax_year_end", "share_class", "dates_acquired", "election_code")
_PFIC_S1_FLAGS = ("insurance_1297f2", "marketable_stock", "cfc", "income_or_asset_test")
_PFIC_S2_TEXT = ("g", "i", "l")
_PFIC_S2_SIGNED = ("c", "d")
_PFIC_S2_NONNEG = ("e", "f", "h", "j", "k", "m", "n")


def _pfic_rows(rows):
    if not isinstance(rows, list) or not rows or len(rows) > 12:
        _refuse("Part VII", "Part VII takes 1 to 12 PFIC rows (the form's rows A-L); attach a statement for more.",
                "Supply 1 to 12 rows and attach a statement for more.")
    seen, out = set(), []
    for n, row in enumerate(rows, start=1):
        label = f"PFIC row {n}"
        if not isinstance(row, dict) or set(row) != {"name", "id", "section1", "section2"}:
            _refuse("Part VII", f"{label} needs name, id, section1 and section2.",
                    "Give each PFIC name, id, section1 and section2.")
        name = _text(row["name"], f"{label} column (a) name", "a")
        ident = _text(row["id"], f"{label} column (b) EIN or reference ID", "b")
        if ident.upper() in _PLACEHOLDERS:
            _refuse("b", f"{label} column (b) cannot be {ident!r}; enter the EIN or reference ID number.",
                    "Enter the EIN or reference ID number.")
        if (name, ident) in seen:
            _refuse("Part VII", f"{label}: PFIC {name} ({ident}) is listed twice.", "List this PFIC only once.")
        seen.add((name, ident))
        s1 = _mapping(row["section1"], f"{label} section1", "f")
        if set(s1) != set(_PFIC_S1_TEXT) | set(_PFIC_S1_FLAGS) | {"shares_end", "value_end"}:
            _refuse("Part VII", f"{label} section1 needs address, dates, share class, election code, shares_end, "
                                "value_end and the four yes/no flags.",
                    "Supply every Section 1 field for the PFIC row.")
        one = {k: _text(s1[k], f"{label} section1 {k}", "f") for k in _PFIC_S1_TEXT}
        one.update({k: _bool(s1[k], f"{label} section1 {k}", "k") for k in _PFIC_S1_FLAGS})
        one.update({k: _amount(s1[k], f"{label} section1 {k}", "h", nonneg=True)
                    for k in ("shares_end", "value_end")})
        s2 = _mapping(row["section2"], f"{label} section2", "c")
        expected = set(_PFIC_S2_TEXT) | set(_PFIC_S2_SIGNED) | set(_PFIC_S2_NONNEG)
        if set(s2) != expected:
            _refuse("Part VII", f"{label} section2 needs columns (c)-(n) (dates g, i, l; amounts c, d, e, f, h, j, k, m, n).",
                    "Supply every Section 2 column for the PFIC row.")
        two = {k: _text(s2[k], f"{label} section2 column ({k})", k, required=False) for k in _PFIC_S2_TEXT}
        two.update({k: _amount(s2[k], f"{label} section2 column ({k})", k) for k in _PFIC_S2_SIGNED})
        two.update({k: _amount(s2[k], f"{label} section2 column ({k})", k, nonneg=True) for k in _PFIC_S2_NONNEG})
        two["o"] = two["m"] - two["n"]
        out.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident, "section1": one, "section2": two})
    return out


def part7_pfic(rows, *, reviewed):
    """Schedule K-2 (Form 8865) Part VII: PFIC information, with Section 2 (o) = (m) - (n)."""
    if reviewed is not True:
        _refuse("Part VII", "Part VII requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    return {"rows": _pfic_rows(rows),
            "review": ["Part VII columns (c)-(o) are entered reviewed CFC/PFIC figures; the Form 8621 QEF, "
                       "mark-to-market and section 1291 computations are not built.",
                       "Column (o) is column (m) minus column (n) as the instructions state."],
            "source": "2025 Schedule K-2 (Form 8865) Part VII; i8865k23 (2025) pages 20-23"}


def part7_pfic_k3(rows, shares, *, reviewed):
    """Every partner's Schedule K-3 Part VII."""
    base = _fractions(shares)
    k2 = part7_pfic(rows, reviewed=reviewed)
    k3 = {}
    for pid in base:
        out_rows = []
        for src in k2["rows"]:
            s1 = dict(src["section1"])
            for k in ("shares_end", "value_end"):
                s1[k] = split_amount(src["section1"][k], base)[pid]
            s2 = {k: src["section2"][k] for k in _PFIC_S2_TEXT}
            for k in _PFIC_S2_SIGNED + _PFIC_S2_NONNEG:
                s2[k] = split_amount(src["section2"][k], base)[pid]
            s2["o"] = s2["m"] - s2["n"]
            out_rows.append({"row": src["row"], "name": src["name"], "id": src["id"],
                             "section1": s1, "section2": s2})
        k3[pid] = {"rows": out_rows}
    for index, src in enumerate(k2["rows"]):
        if sum(k3[pid]["rows"][index]["section2"]["o"] for pid in base) != src["section2"]["o"]:
            _refuse("Part VII", "The Schedules K-3 Part VII column (o) don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3, "review": k2["review"], "source": k2["source"]}


# ---------------------------------------------------------------------------
# Part VIII: Base Erosion and Anti-Abuse Tax (section 59A)
# ---------------------------------------------------------------------------

_BEAT_ROWS = ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")
_BEAT_COLS = ("a", "b", "c")


def _beat_row(line, value, *, nonneg=True):
    if not isinstance(value, dict) or set(value) != set(_BEAT_COLS):
        _refuse(line, f"Part VIII line {line} needs columns (a), (b) and (c).",
                "Supply columns a, b and c.")
    return {c: _amount(value[c], f"Part VIII line {line} column ({c})", line, nonneg=nonneg) for c in _BEAT_COLS}


def part8_beat(section1, section2, *, reviewed):
    """Schedule K-2 (Form 8865) Part VIII: BEAT information.

    section1: {"1".."5": {"a","b","c"}}; lines 1-4 take (a) and (b) and compute (c) = (a) - (b);
    line 5 is entered in all three columns.
    section2: {"7".."18": {"a","b","c"}}; line 19 column (c) is computed from lines 7-16 less 17 and 18.
    """
    if reviewed is not True:
        _refuse("Part VIII", "Part VIII requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(section1, dict) or set(section1) != {"1", "2", "3", "4", "5"}:
        _refuse("Section 1", "Part VIII Section 1 needs lines 1 through 5.",
                "Supply lines 1-5.")
    out1 = {}
    for line in ("1", "2", "3", "4"):
        row = section1[line]
        if not isinstance(row, dict) or set(row) != {"a", "b"}:
            _refuse(line, f"Part VIII Section 1 line {line} needs columns (a) and (b); column (c) is figured.",
                    "Supply columns a and b; column c = a - b.")
        a = _amount(row["a"], f"Part VIII Section 1 line {line} (a)", line, nonneg=True)
        b = _amount(row["b"], f"Part VIII Section 1 line {line} (b)", line, nonneg=True)
        if b > a:
            _refuse(line, f"Part VIII Section 1 line {line} column (b) is more than column (a).",
                    f"Correct line {line} so ECI gross receipts do not exceed total gross receipts.")
        out1[line] = {"a": a, "b": b, "c": a - b}
    line5 = section1["5"]
    if not isinstance(line5, dict) or set(line5) != set(_BEAT_COLS):
        _refuse("5", "Part VIII Section 1 line 5 needs columns (a), (b) and (c).",
                "Supply columns a, b and c.")
    out1["5"] = {c: _amount(line5[c], f"Part VIII Section 1 line 5 ({c})", "5", nonneg=True) for c in _BEAT_COLS}

    if not isinstance(section2, dict) or set(section2) - set(_BEAT_ROWS) - {"17", "18"} - {"19"}:
        _refuse("Section 2", "Part VIII Section 2 lines are 7-18 (and line 19 is figured).",
                "Use lines 7 through 18.")
    if "19" in section2:
        given19 = section2["19"]
        if not isinstance(given19, dict) or any(str(given19.get(c, "0.00")) not in ("0", "0.00", "") for c in ("a", "b")):
            _refuse("19", "Part VIII line 19 is figured for column (c) only; columns (a) and (b) are not built.",
                    "Remove line 19; Taxora computes column (c) from lines 7-16 less 17 and 18.")
    out2 = {}
    for line in _BEAT_ROWS:
        if line not in section2:
            _refuse(line, f"Part VIII Section 2 line {line} is missing; enter 0.00 if none.",
                    f"Supply line {line} with columns a, b and c.")
        out2[line] = _beat_row(line, section2[line])
    for line in ("17", "18"):
        if line not in section2:
            _refuse(line, f"Part VIII Section 2 line {line} is missing; enter 0.00 if none.",
                    f"Supply line {line} with column c (and zeros in a and b).")
        row = _beat_row(line, section2[line])
        if row["a"] != ZERO or row["b"] != ZERO:
            _refuse(line, f"Part VIII Section 2 line {line} is a column (c) amount only per the instructions.",
                    "Enter 0.00 in columns (a) and (b).")
        out2[line] = row
    benefits = sum((out2[line]["c"] for line in _BEAT_ROWS), ZERO) - out2["17"]["c"] - out2["18"]["c"]
    if benefits < ZERO:
        _refuse("19", "Part VIII line 19 column (c) is below zero.", "Check lines 7-18.")
    out2["19"] = {"c": benefits}
    review = ["Part VIII Section 1 lines 1c-4c are column (a) minus column (b).",
              "Part VIII Section 2 line 19 column (c) is the sum of lines 7-16 column (c) less lines 17 and 18 column (c); "
              "columns (a) and (b) of line 19 are not figured.",
              "Line 16 needs the attached statement of other payments; line 18 needs the Worksheet B statement."]
    return {"section1": out1, "section2": out2, "review": review,
            "source": "2025 Schedule K-2 (Form 8865) Part VIII; i8865k23 (2025) pages 23-27"}


def part8_beat_k3(section1, section2, shares, *, partner_info, reviewed):
    """Every eligible partner's Schedule K-3 Part VIII.

    partner_info: {partner_id: {"kind": ..., "small": bool}}.
    - individual and s_corporation partners get no Part VIII (instructions).
    - small partners (interest < 10%, allocations < 10%, FMV < $25M) get no Part VIII
      (exception; confirm the facts in partner_info).
    - RIC and REIT partners get Section 1 lines 1-4 only (instructions).
    """
    base = _fractions(shares)
    if not isinstance(partner_info, dict) or set(partner_info) != set(base):
        _refuse("Part VIII", "K-3 Part VIII needs partner_info (kind and small flag) for every partner.",
                "Give each partner's kind and small yes/no so the Part VIII exceptions can be applied.")
    kinds = {"corporation", "partnership", "trust", "estate", "foreign", "individual", "s_corporation",
             "ric", "reit", "other"}
    for pid, info in partner_info.items():
        if (not isinstance(info, dict) or set(info) != {"kind", "small"} or info["kind"] not in kinds
                or not isinstance(info["small"], bool)):
            _refuse("Part VIII", f"Partner {pid} needs kind (one of the listed kinds) and small (true/false).",
                    "Supply kind and small for the partner.")
    k2 = part8_beat(section1, section2, reviewed=reviewed)
    eligible = [pid for pid in base if partner_info[pid]["kind"] not in ("individual", "s_corporation")
                and not partner_info[pid]["small"]]
    full = [pid for pid in eligible if partner_info[pid]["kind"] not in ("ric", "reit")]
    kind_note = [f"{pid}: no Schedule K-3 Part VIII (individual, S corporation or small partner)."
                 for pid in base if pid not in eligible]
    k3 = {}
    # Section 1 lines 1-4 for every eligible partner; split a and b and derive c = a - b.
    for pid in eligible:
        sec1 = {}
        for line in ("1", "2", "3", "4"):
            a = split_amount(k2["section1"][line]["a"], base)[pid]
            b = split_amount(k2["section1"][line]["b"], base)[pid]
            if b > a:
                _refuse(line, f"Partner {pid}'s Section 1 line {line} column (b) is more than column (a) after rounding.",
                        "Review the partner shares so ECI gross receipts do not exceed total gross receipts.")
            sec1[line] = {"a": a, "b": b, "c": a - b}
        k3[pid] = {"section1": sec1}
        if partner_info[pid]["kind"] in ("ric", "reit"):
            k3[pid]["section1_limited_to_lines_1_to_4"] = True
    # Section 1 line 5 and Section 2 for full partners.
    for pid in full:
        parts = {c: split_amount(k2["section1"]["5"][c], base)[pid] for c in _BEAT_COLS}
        k3[pid]["section1"]["5"] = parts
        sec2 = {}
        for line in _BEAT_ROWS:
            sec2[line] = {c: split_amount(k2["section2"][line][c], base)[pid] for c in _BEAT_COLS}
        for line in ("17", "18"):
            val = split_amount(k2["section2"][line]["c"], base)[pid]
            sec2[line] = {"a": ZERO, "b": ZERO, "c": val}
        benefits = sum((sec2[line]["c"] for line in _BEAT_ROWS), ZERO) - sec2["17"]["c"] - sec2["18"]["c"]
        if benefits < ZERO:
            _refuse("19", f"Partner {pid}'s Part VIII line 19 column (c) is below zero.",
                    "Review the partner shares and lines 7-18.")
        sec2["19"] = {"c": benefits}
        k3[pid]["section2"] = sec2
    if set(full) == set(base):
        if sum(k3[p]["section2"]["19"]["c"] for p in full) != k2["section2"]["19"]["c"]:
            _refuse("19", "The Schedules K-3 Part VIII line 19 column (c) don't add up to Schedule K-2.",
                    "Check the partner shares so the Schedules K-3 add up to Schedule K-2.")
    else:
        kind_note = kind_note + (["Schedules K-3 Part VIII do not add up to Schedule K-2 because the instructions "
                                  "omit Part VIII (or Section 2) for some partners (individual, S corporation, "
                                  "small, RIC or REIT partners)."])
    return {"k2": k2, "k3": k3, "partner_notes": kind_note, "review": k2["review"] + kind_note,
            "source": k2["source"]}


# ---------------------------------------------------------------------------
# Whole-schedule builders for the adapters
# ---------------------------------------------------------------------------

PART_KEYS = ("part2", "part3", "part4", "part5", "part6", "part7", "part8")


def _part3_k2(part3, part2_result, category_code):
    if not isinstance(part3, dict) or not part3 or set(part3) - {"section1", "section2", "section3", "section4", "section5"}:
        _refuse("Part III", "Part III needs section1 through section5.",
                "Supply the Part III sections as a JSON object.")
    out = {}
    if "section1" in part3:
        s1 = _mapping(part3["section1"], "Part III section1", "Section 1")
        if part2_result is None:
            _refuse("Part III Section 1", "Part III Section 1 needs Part II to check the line 32 tie.",
                    "Include Part II inputs with Part III Section 1 (line 32 may be 0.00).")
        target = (part2_result["lines"]["32"]["total"]["g"]
                  if "32" in part2_result["lines"] else ZERO)
        out["section1"] = part3_section1(gross_receipts=s1.get("gross_receipts", []), rd_us=s1.get("rd_us", []),
                                         rd_foreign=s1.get("rd_foreign", []), part2_line32_total=target,
                                         reviewed=True)
    if "section2" in part3:
        out["section2"] = part3_section2(columns=_mapping(part3["section2"], "section2", "Section 2").get("columns"),
                                         reviewed=True)
    if "section3" in part3:
        out["section3"] = part3_section3(columns=_mapping(part3["section3"], "section3", "Section 3").get("columns"),
                                         reviewed=True)
    if "section4" in part3:
        out["section4"] = part3_section4(_mapping(part3["section4"], "section4", "Section 4"), category_code=category_code)
    if "section5" in part3:
        out["section5"] = part3_section5(lines=_mapping(part3["section5"], "section5", "Section 5").get("lines"),
                                         reviewed=True)
    return out


def _part4_k2(part4):
    if not isinstance(part4, dict) or not part4 or set(part4) - {"section1", "section2", "section3"}:
        _refuse("Part IV", "Part IV needs section1, section2 and/or section3.",
                "Supply the Part IV sections as a JSON object.")
    out = {}
    if "section1" in part4:
        out["section1"] = part4_section1(lines=_mapping(part4["section1"], "part4 section1", "Section 1").get("lines"),
                                         reviewed=True)
    if "section2" in part4:
        out["section2"] = part4_section2(lines=_mapping(part4["section2"], "part4 section2", "Section 2").get("lines"),
                                         reviewed=True)
    if "section3" in part4:
        out["section3"] = part4_section3(lines=_mapping(part4["section3"], "part4 section3", "Section 3").get("lines"),
                                         reviewed=True)
    return out


def _part8_k2(part8):
    if not isinstance(part8, dict) or set(part8) != {"section1", "section2"}:
        _refuse("Part VIII", "Part VIII needs section1 and section2.",
                "Supply both sections as a JSON object.")
    return part8_beat(part8["section1"], part8["section2"], reviewed=True)


def build_k2(data, *, reviewed):
    """Build the requested Schedule K-2 (Form 8865) parts from one reviewed input mapping."""
    if reviewed is not True:
        _refuse("Calculate", "Schedule K-2 (Form 8865) requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(data, dict) or not data:
        _refuse("Calculate", "Enter the Schedule K-2 (Form 8865) inputs in answers.",
                "Supply part2 through part8 inputs.")
    unknown = set(data) - set(PART_KEYS) - {"category_code"}
    if unknown:
        _refuse("Calculate", "Unknown Schedule K-2 input key(s): " + ", ".join(sorted(unknown)) + ".",
                "Use part2 through part8 or category_code.")
    if not set(data) & set(PART_KEYS):
        _refuse("Calculate", "Supply at least one Schedule K-2 part (part2 through part8).",
                "Supply at least one part input.")
    category_code = data.get("category_code")
    result, reviews, p2 = {}, [], None
    if "part2" in data:
        p2 = part2(data["part2"], category_code=category_code)
        result["part2"], reviews = p2, reviews + p2["review"]
    if "part3" in data:
        p3 = _part3_k2(data["part3"], p2, category_code)
        result["part3"] = p3
        for section in p3.values():
            reviews += section.get("review", [])
    if "part4" in data:
        p4 = _part4_k2(data["part4"])
        result["part4"] = p4
    if "part5" in data:
        p5 = part5_distributions(data["part5"], reviewed=True)
        result["part5"], reviews = p5, reviews + p5["review"]
    if "part6" in data:
        p6d = _mapping(data["part6"], "Part VI inputs", "Part VI")
        p6 = part6_inclusions(separate_category=p6d.get("separate_category"), us_source=p6d.get("us_source"),
                              cfcs=p6d.get("cfcs"), reviewed=True)
        result["part6"], reviews = p6, reviews + p6["review"]
    if "part7" in data:
        p7 = part7_pfic(data["part7"], reviewed=True)
        result["part7"], reviews = p7, reviews + p7["review"]
    if "part8" in data:
        p8 = _part8_k2(data["part8"])
        result["part8"], reviews = p8, reviews + p8["review"]
    result["review"], result["source"] = reviews, SOURCE
    return result


def build_k3(data, *, shares, reviewed, special=None, options=None):
    """Build Schedule K-2 and every partner's Schedule K-3 (Form 8865).

    options:
      pfic_as_to_partner: {partner: bool} - required with part5.
      partner_kinds: {partner: kind} - required with part4; corporate kinds are
        "domestic_corporation" and "unknown"; "partnership_with_corporate_partner" is not built.
      partner_qbai_specific: {corporate partner: "0.00"} - required with part4.
      partner_info: {partner: {"kind": ..., "small": bool}} - required with part8.
    """
    if reviewed is not True:
        _refuse("Calculate", "Schedules K-2 and K-3 (Form 8865) require an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    base = _fractions(shares)
    if special is None:
        special = {}
    if not isinstance(special, dict):
        _refuse("Calculate", "special must be a JSON object keyed by part (part2).",
                "Enter special as a JSON object, or leave it out.")
    if set(special) - {"part2"}:
        _refuse("Calculate", "Unknown special allocation part(s): " + ", ".join(sorted(special)) + ".",
                "Only part2 special allocations are supported.")
    options = options or {}
    if not isinstance(options, dict):
        _refuse("Calculate", "options must be a JSON object.", "Supply the K-3 options as a JSON object.")
    if not isinstance(data, dict) or not data:
        _refuse("Calculate", "Enter the Schedule K-2/K-3 (Form 8865) inputs in answers.",
                "Supply part2 through part8 inputs.")
    unknown = set(data) - set(PART_KEYS) - {"category_code"}
    if unknown:
        _refuse("Calculate", "Unknown Schedule K-3 input key(s): " + ", ".join(sorted(unknown)) + ".",
                "Use part2 through part8 or category_code.")
    if not set(data) & set(PART_KEYS):
        _refuse("Calculate", "Supply at least one Schedule K-2/K-3 part (part2 through part8).",
                "Supply at least one part input.")
    k2 = build_k2(data, reviewed=True)
    k3 = {pid: {} for pid in base}
    k3_p2 = {}
    if "part2" in data:
        split = part2_k3(data["part2"], shares, category_code=data.get("category_code"),
                         special=special.get("part2"))
        k2["part2"], k3_p2 = split["k2"], split["k3"]
        for pid in base:
            k3[pid]["part2"] = k3_p2[pid]
    if "part3" in data:
        part3 = data["part3"]
        if not isinstance(part3, dict) or not part3 or set(part3) - {"section1", "section2", "section3", "section4", "section5"}:
            _refuse("Part III", "Part III needs section1 through section5.",
                    "Supply the Part III sections as a JSON object.")
        for pid in base:
            k3[pid]["part3"] = {}
        if "section1" in part3:
            s1 = _mapping(part3["section1"], "Part III section1", "Section 1")
            if "part2" not in data:
                _refuse("Part III Section 1", "Part III Section 1 K-3 needs Part II inputs to check each K-3 line 32 tie.",
                        "Include Part II inputs with Part III Section 1.")
            line32 = {pid: k3_p2[pid]["lines"]["32"]["total"]["g"] if "32" in k3_p2[pid]["lines"] else ZERO
                      for pid in base}
            k2_line32 = (k2["part2"]["lines"]["32"]["total"]["g"]
                         if "part2" in k2 and "32" in k2["part2"]["lines"] else ZERO)
            split = part3_section1_k3(
                {"gross_receipts": s1.get("gross_receipts", []), "rd_us": s1.get("rd_us", []),
                 "rd_foreign": s1.get("rd_foreign", [])}, shares, k2_line32_total=k2_line32, line32_by_partner=line32)
            for pid in base:
                k3[pid]["part3"]["section1"] = split["k3"][pid]
        if "section2" in part3:
            split = part3_section2_k3(part3["section2"], shares)
            for pid in base:
                k3[pid]["part3"]["section2"] = split["k3"][pid]
        if "section3" in part3:
            split = part3_section3_k3(part3["section3"], shares)
            for pid in base:
                k3[pid]["part3"]["section3"] = split["k3"][pid]
        if "section4" in part3:
            split = part3_section4_k3(part3["section4"], shares, category_code=data.get("category_code"))
            for pid in base:
                k3[pid]["part3"]["section4"] = split["k3"][pid]
        if "section5" in part3:
            split = part3_section5_k3(part3["section5"], shares)
            for pid in base:
                k3[pid]["part3"]["section5"] = split["k3"][pid]
    if "part4" in data:
        part4 = data["part4"]
        secs = _part4_k2(part4)
        partner_kinds = options.get("partner_kinds")
        if not isinstance(partner_kinds, dict) or set(partner_kinds) != set(base):
            _refuse("Part IV", "K-3 Part IV needs partner_kinds for every partner.",
                    "Give partner_kinds for every partner in the shares.")
        corporate = sorted(pid for pid, kind in partner_kinds.items()
                           if kind in ("domestic_corporation", "unknown"))
        for pid, kind in partner_kinds.items():
            if kind == "partnership_with_corporate_partner":
                _refuse("Part IV", f"Partner {pid} is a partnership with a corporate partner; its Schedule K-3 "
                                   "Part IV is not built.",
                        "Taxora does not figure a tiered corporate partner; prepare Part IV outside Taxora.")
            if kind not in ("domestic_corporation", "unknown", "individual", "estate", "trust", "foreign",
                            "reit", "ric", "s_corporation", "partnership_without_corporate_partner"):
                _refuse("Part IV", f"Partner {pid} has an unknown partner kind; use 'unknown' if it is unknown.",
                        "Use one of the listed partner kinds.")
        if not corporate:
            _refuse("Part IV", "No partner is a domestic corporation (or unknown): Schedule K-2/K-3 Part IV is "
                               "not required, so leave part4 out.",
                    "Leave out part4 when no partner is a domestic corporation or unknown.")
        partner_qbai = options.get("partner_qbai_specific")
        if not isinstance(partner_qbai, dict) or set(partner_qbai) != set(corporate):
            _refuse("Part IV", "K-3 Part IV needs partner_qbai_specific for each domestic corporate partner.",
                    "Enter partner_qbai_specific for each domestic corporate partner.")
        for pid, value in partner_qbai.items():
            if value is None or _amount(value, f"partner {pid}'s partner-specific QBAI basis", "8") != ZERO:
                _refuse("Part IV", f"Partner {pid}'s partner-specific QBAI basis must be 0.00: a nonzero amount "
                                   "is not built.",
                        "Enter 0.00; a nonzero partner-specific QBAI basis is not supported.")
        from taxora.k3_part4_partner_share import part4_partner_share
        for pid in corporate:
            share = shares[pid]
            if not isinstance(share, dict) or set(share) != {"numerator", "denominator"}:
                _refuse("Part IV", f"Partner {pid}'s share must be numerator and denominator.", "Correct the share.")
            k3[pid]["part4"] = part4_partner_share(
                partner_kind="domestic_corporation", share=share,
                section1=secs.get("section1"), section2=secs.get("section2"), section3=secs.get("section3"),
                partner_qbai_specific=partner_qbai[pid], reviewed=True)
    if "part5" in data:
        split = part5_distributions_k3(data["part5"], shares, reviewed=True,
                                       pfic_as_to_partner=options.get("pfic_as_to_partner"))
        k2["part5"] = split["k2"]
        for pid in base:
            k3[pid]["part5"] = split["k3"][pid]
    if "part6" in data:
        p6d = _mapping(data["part6"], "Part VI inputs", "Part VI")
        split = part6_inclusions_k3(separate_category=p6d.get("separate_category"), us_source=p6d.get("us_source"),
                                    cfcs=p6d.get("cfcs"), shares=shares, reviewed=True)
        k2["part6"] = split["k2"]
        for pid in base:
            k3[pid]["part6"] = split["k3"][pid]
    if "part7" in data:
        split = part7_pfic_k3(data["part7"], shares, reviewed=True)
        k2["part7"] = split["k2"]
        for pid in base:
            k3[pid]["part7"] = split["k3"][pid]
    if "part8" in data:
        split = part8_beat_k3(data["part8"]["section1"], data["part8"]["section2"], shares,
                              partner_info=options.get("partner_info"), reviewed=True)
        k2["part8"] = split["k2"]
        for pid in base:
            k3[pid]["part8"] = split["k3"].get(pid)
        k2["review"] = k2.get("review", []) + split["review"]
    return {"k2": k2, "k3": k3, "shares": shares, "review": k2.get("review", []), "source": SOURCE}
