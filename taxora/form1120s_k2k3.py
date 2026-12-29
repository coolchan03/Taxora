"""Schedules K-2 and K-3 (Form 1120-S), tax year 2025: calculation engine.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 1120-S) 2025, f1120sk2--2025.pdf (14 pages).
- Schedule K-3 (Form 1120-S) 2025, f1120sk3--2025.pdf (15 pages).
- Instructions for Schedules K-2 and K-3 (Form 1120-S) (2025), i1120s23--2025.pdf.
- Shareholder's Instructions for Schedule K-3 (Form 1120-S) (2025), i1120sk3--2025.pdf.

Computed arithmetic (stated by the pinned form or instructions):
- Part II: column (g) total = columns (a) through (f); line 24 = lines 1 through 23;
  line 32 carries SIC-code rows; line 54 = lines 25 through 50; line 55 = line 24 - line 54.
  Line 24 country rows combine every country-keyed income line by country.
- Part III Section 1: column (g) = (a) through (f); the line 2 (2A + 2B) total must equal
  Part II line 32 (instructions, Section 1 line 2). Schedule K-3 uses the shareholder's own
  Schedule K-3 Part II line 32 for that tie.
- Part III Section 2: line 6a = lines 1 + 2 - (3 + 4 + 5); lines 6b-6d cannot exceed line 6a;
  column (g) totals columns (a) through (f). Line 2 is reserved on the 1120-S form.
- Part III Section 3: line 1 rows A-F by country/tax type (Paid or Accrued); line 2 reductions
  A-G (B reserved, negative); line 3 redeterminations A-C; lines 4-6 reserved; column (g)
  total = the entered category columns.
- Part IV: columns (h) = (e) x (g) and (i) = (f) x (g), rounded half-up to the cent.
- Part V: line 1 = sum of CFC rows A-K for each column (d)-(n).
- Part VI: Section 2 column (o) = column (m) - column (n) (gain or loss on disposition).
- Part VII: line 5 Total = sum of lines 1a-1m, 2, 3 and 4 for each amount column (ii)-(iv).

Each Schedule K-3 part is the shareholder's distributive share of the Schedule K-2 amounts.
Shares are exact fractions {numerator, denominator} adding to 1; amounts are split to the
cent by largest remainders so the Schedules K-3 add back to Schedule K-2 cell by cell.

Refused: every rule in the pinned forms/instructions that rejects a value (reserved lines,
bad country code, amounts in columns that are computed, missing cells, shares not adding to 1,
a K-3 total that does not add back to Schedule K-2, and any unsupported part). Part VII uses
Schedule Q (Form 5471) figures entered by the reviewer; Schedule Q itself is not computed.

Not built: the section 951/951A/960 computations behind the Part V/VII entries, the Form 1116/1118
apportionment itself, PTEP groups, and Form 8621 computations. No filing-readiness claim.
"""
from decimal import Decimal, ROUND_HALF_UP
from fractions import Fraction
import re

from taxora.diagnostics import refuse
from taxora.money import money

FORM = "Schedules K-2 and K-3 (Form 1120-S)"
SOURCE = ("2025 Schedules K-2 and K-3 (Form 1120-S); Instructions for Schedules K-2 and K-3 "
          "(Form 1120-S) (2025)")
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
_PLACEHOLDERS = {"FOREIGNUS", "APPLIED FOR"}

# Part II line groups on Schedule K-2 (Form 1120-S), pages 1-5.
P2_RESERVED = {9, 22, 23}
P2_COUNTRY = {1, 2, 3, 4, 6, 7, 8, 10, 11, 12, 13, 14, 15, 19, 20}
P2_TOTAL_ONLY = {16, 17, 18, 21}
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
        _refuse("Shares", "Shares must be {id: {numerator, denominator}} for each shareholder.",
                "Supply each shareholder's share as a numerator and positive denominator.")
    out = {}
    for sid, share in shares.items():
        if (not isinstance(sid, str) or not sid.strip() or not isinstance(share, dict)
                or set(share) != {"numerator", "denominator"}
                or not all(type(share[k]) is int for k in share)
                or share["denominator"] <= 0 or share["numerator"] < 0):
            _refuse("Shares", f"Shareholder {sid!r}'s share needs whole numerator and positive denominator.",
                    "Enter a whole numerator of zero or more and a positive denominator.")
        out[sid] = Fraction(share["numerator"], share["denominator"])
    if sum(out.values()) != 1:
        _refuse("Shares", "The shareholders' shares must add up to 1.",
                "Correct the shareholder shares so they add up to 1.")
    return out


def split_amount(amount, fractions):
    """Split a signed cent amount by fractions, exact to the cent (largest remainders)."""
    sign = -1 if amount < ZERO else 1
    cents = int(abs(amount) * 100)
    exact = {sid: Fraction(cents) * f for sid, f in fractions.items()}
    floor = {sid: int(v) for sid, v in exact.items()}
    for sid in sorted(fractions, key=lambda s: (-(exact[s] - floor[s]), s))[:cents - sum(floor.values())]:
        floor[sid] += 1
    return {sid: Decimal(sign * floor[sid]) / 100 for sid in fractions}


# ---------------------------------------------------------------------------
# Part II: Foreign Tax Credit Limitation
# ---------------------------------------------------------------------------

def _part2_line(n_text):
    if not isinstance(n_text, str) or not n_text.isdigit():
        _refuse("Part II", 'A Part II line must be a number string such as "11".',
                'Give the line as a number string such as "11".')
    n = int(n_text)
    if n in P2_RESERVED:
        _refuse("Part II", f"Part II line {n} is reserved for future use on the 2025 Schedule K-2 (Form 1120-S).",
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
    """Schedule K-2 (Form 1120-S) Part II from entered items.

    items: [{"line": "2", "column": "d", "amount": "10000.00", "country": "AA"}, ...].
    Line 32 rows take "sic" instead of "country". category_code is the code printed in the
    column (e) header and is required when column (e) holds an amount.
    """
    if not isinstance(items, list):
        _refuse("Part II", "Part II items must be a list.", "Supply the items as a JSON list.")
    cells = {}
    review = []
    used_e = False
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
            _refuse("Part II column (f)", "Code XX goes only in column (f), for income the shareholder sources.",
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
            "source": "2025 Schedule K-2 (Form 1120-S) Part II; i1120s23 (2025) pages 10-13"}


def part2_k3(items, shares, *, category_code=None, special=None):
    """Schedule K-2 Part II and each shareholder's Schedule K-3 Part II."""
    base = _fractions(shares)
    special = special or {}
    if not isinstance(special, dict):
        _refuse("Part II", "special must map a line to the shareholders' shares for that line.",
                "Supply special as a map from line to shareholder shares.")
    by_line = {}
    for line, s in special.items():
        f = _fractions(s)
        if set(f) != set(base):
            _refuse("Part II", f"The special allocation for line {line} must list the same shareholders.",
                    "List the same shareholders as the base shares.")
        by_line[str(_part2_line(line))] = f
    k2 = part2(items, category_code=category_code)
    per = {sid: [] for sid in base}
    for item in items:
        f = by_line.get(str(int(item["line"])), base)
        for sid, amt in split_amount(_amount(item["amount"], "Part II item", str(item["line"])), f).items():
            per[sid].append(dict(item, amount=str(amt)))
    k3 = {sid: part2(rows, category_code=category_code) for sid, rows in per.items()}
    for key in ("24", "54", "55"):
        for c in COLUMNS + ("g",):
            if sum(k3[sid]["lines"][key]["total"][c] for sid in k3) != k2["lines"][key]["total"][c]:
                _refuse("Part II", f"The Schedules K-3 don't add up to Schedule K-2 line {key} column ({c}).",
                        "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part III: Other Information for Preparation of Form 1116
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
    """Schedule K-2 Part III Section 1 (R&E expense apportionment factors)."""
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
            "source": "2025 Schedule K-2 (Form 1120-S) Part III Section 1; i1120s23 (2025) page 13"}


def part3_section1_k3(inputs, shares, *, k2_line32_total, line32_by_shareholder):
    """Each shareholder's Schedule K-3 Part III Section 1; line 2 ties to the K-3 Part II line 32."""
    base = _fractions(shares)
    if not isinstance(inputs, dict) or set(inputs) != {"gross_receipts", "rd_us", "rd_foreign"}:
        _refuse("Part III Section 1", "K-3 Section 1 inputs need gross_receipts, rd_us and rd_foreign.",
                "Supply the three row lists.")
    if not isinstance(line32_by_shareholder, dict) or set(line32_by_shareholder) != set(base):
        _refuse("Part III Section 1", "K-3 Section 1 needs the Schedule K-3 Part II line 32 total for every shareholder.",
                "Include Part II inputs with Part III Section 1 so the K-3 line 32 tie can be checked.")
    k2 = part3_section1(**inputs, part2_line32_total=k2_line32_total, reviewed=True)
    # Split each row's columns, keeping SIC code and row order.
    def split_rows(rows):
        out = {sid: [] for sid in base}
        for row in rows:
            parts = {c: split_amount(_amount(row["columns"][c], "row", "1"), base) for c in COLUMNS}
            for sid in base:
                out[sid].append({"sic": row["sic"], "columns": {c: str(parts[c][sid]) for c in COLUMNS}})
        return out
    per = {sid: {} for sid in base}
    for key, rows in (("gross_receipts", inputs["gross_receipts"]),
                      ("rd_us", inputs["rd_us"]), ("rd_foreign", inputs["rd_foreign"])):
        split = split_rows(rows)
        for sid in base:
            per[sid][key] = split[sid]
    k3 = {sid: part3_section1(part2_line32_total=line32_by_shareholder[sid], reviewed=True, **per[sid])
          for sid in base}
    for sid in base:
        if k3[sid]["line2_total"] != _amount(line32_by_shareholder[sid], "K-3 line 32 total", "2", nonneg=True):
            _refuse("Part III Section 1", f"The Schedule K-3 for {sid} Section 1 line 2 does not add up to its "
                                           "Schedule K-3 Part II line 32.",
                    "Review the shareholder shares so each K-3 ties to its own Part II line 32.")
    return {"k2": k2, "k3": k3}


S2_INPUTS = ("1", "2", "3", "4", "5", "6b", "6c", "6d", "7", "8")
S2_COLUMNS = ("a", "b", "c", "d", "e", "f")


def part3_section2(*, columns, reviewed):
    """Schedule K-2 (Form 1120-S) Part III Section 2 (interest expense apportionment factors)."""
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
        a = {k: _amount(vals[k], f"Section 2 ({col}) line {k}", k, nonneg=True) for k in S2_INPUTS}
        if a["2"] != ZERO:
            _refuse("2", f"Section 2 ({col}) line 2 is reserved for future use on the 2025 Schedule K-2 (Form 1120-S).",
                    "Enter 0.00 on line 2.")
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
            "source": "2025 Schedule K-2 (Form 1120-S) Part III Section 2; i1120s23 (2025) pages 13-14"}


def part3_section2_k3(inputs, shares):
    """Each shareholder's Schedule K-3 Part III Section 2 (shares of every cell)."""
    if not isinstance(inputs, dict) or set(inputs) != {"columns"}:
        _refuse("Part III Section 2", "K-3 Section 2 inputs need columns {a..f: {line: amount}}.",
                "Supply the columns mapping.")
    base = _fractions(shares)
    k2 = part3_section2(columns=inputs["columns"], reviewed=True)
    per = {sid: {"columns": {c: {} for c in S2_COLUMNS}} for sid in base}
    for col in S2_COLUMNS:
        for line in S2_INPUTS:
            parts = split_amount(_amount(inputs["columns"][col][line], "Section 2 line", line), base)
            for sid in base:
                per[sid]["columns"][col][line] = str(parts[sid])
    k3 = {sid: part3_section2(columns=per[sid]["columns"], reviewed=True) for sid in base}
    for col in S2_COLUMNS + ("g",):
        if sum(k3[sid]["columns"][col]["6a"] if col != "g" else k3[sid]["total"]["6a"] for sid in k3) != \
                (k2["columns"][col]["6a"] if col != "g" else k2["total"]["6a"]):
            _refuse("6a", f"The Schedules K-3 Section 2 line 6a column ({col}) don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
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


def part3_section3(q, *, category_code=None):
    """Schedule K-2 (Form 1120-S) Part III Section 3 (foreign taxes)."""
    if (not isinstance(q, dict) or not {"method", "line1"} <= set(q)
            or set(q) - {"method", "line1", "line2", "line3"}):
        _refuse("1", "Part III Section 3 needs method and line1 (and may give line2, line3).",
                "Supply method (paid or accrued) and line1 rows.")
    if q["method"] not in ("paid", "accrued"):
        _refuse("1", "Check one box on line 1: paid (cash method) or accrued (accrual method).",
                "Set method to paid or accrued.")
    if not isinstance(q["line1"], list) or not q["line1"]:
        _refuse("1", "Section 3 is completed only when creditable foreign taxes are paid or accrued; "
                     "line1 needs at least one row.",
                "Add a line 1 row, or omit Section 3 when there are no creditable foreign taxes.")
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

    review.append("Attach the statement of dates paid or accrued and exchange rates for lines 1 through 3 (Part I box 4).")
    return {"method": q["method"], "line1": {"rows": rows, "total": total(rows)},
            "line2": {"rows": line2, "total": total(line2.values())},
            "line3": {"rows": line3, "total": total(line3)}, "category_code": category_code,
            "review": review,
            "source": "2025 Schedule K-2 (Form 1120-S) Part III Section 3; i1120s23 (2025) pages 14-15"}


def part3_section3_k3(q, shares, *, category_code=None):
    """Each shareholder's Schedule K-3 Part III Section 3."""
    base = _fractions(shares)
    k2 = part3_section3(q, category_code=category_code)
    per = {sid: {"method": q["method"], "line1": [], "line2": {}, "line3": []} for sid in base}

    def cut(amounts):
        out = {sid: {} for sid in base}
        for k, v in amounts.items():
            for sid, a in split_amount(_amount(v, "Section 3 tax amount", "1"), base).items():
                out[sid][k] = str(a)
        return out

    for r in q["line1"]:
        for sid, a in cut(r["amounts"]).items():
            per[sid]["line1"].append(dict(r, amounts=a))
    for k, v in (q.get("line2") or {}).items():
        for sid, a in cut(v).items():
            per[sid]["line2"][k] = a
    for r in q.get("line3") or []:
        for sid, a in cut(r["amounts"]).items():
            per[sid]["line3"].append(dict(r, amounts=a))
    k3 = {sid: part3_section3(v, category_code=category_code) for sid, v in per.items()}
    for line in ("line1", "line2", "line3"):
        if sum(k3[sid][line]["total"]["g"] for sid in k3) != k2[line]["total"]["g"]:
            _refuse("Part III Section 3", f"The Schedules K-3 Section 3 {line} don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part IV: Distributions From Foreign Corporations
# ---------------------------------------------------------------------------

_DIST_KEYS = {"name", "id", "date", "currency", "e", "f", "g", "j_qualified"}


def part4_distributions(rows, *, reviewed):
    """Schedule K-2 (Form 1120-S) Part IV: distributions from foreign corporations (rows A-O)."""
    if reviewed is not True:
        _refuse("Part IV", "Part IV requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(rows, list) or not rows or len(rows) > 15:
        _refuse("Part IV", "Part IV takes 1 to 15 rows (the form's rows A-O); attach a statement for more.",
                "Supply 1 to 15 rows and attach a statement for more.")
    out, total_h, total_i = [], ZERO, ZERO
    for n, row in enumerate(rows, start=1):
        label = f"Part IV row {n}"
        if not isinstance(row, dict) or set(row) != _DIST_KEYS:
            _refuse("Part IV", f"{label} needs exactly name, id, date, currency, e, f, g and j_qualified.",
                    "Supply exactly the listed fields for the row.")
        name = _text(row["name"], f"{label} column (a) name", "a")
        ident = _text(row["id"], f"{label} column (b) EIN or reference ID", "b")
        if ident.upper() in _PLACEHOLDERS:
            _refuse("b", f"{label} column (b) cannot be {ident!r}; enter the EIN or reference ID number.",
                    "Enter the EIN or reference ID number.")
        date = row["date"]
        if not isinstance(date, str) or not re.fullmatch(r"\d{8}", date):
            _refuse("c", f"{label} column (c) date of distribution must use YYYYMMDD.",
                    "Enter the date as YYYYMMDD.")
        import datetime
        try:
            when = datetime.datetime.strptime(date, "%Y%m%d").date()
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
            "review": ["Part IV is translated at the entered spot rate; the NII PTEP Worksheets 3 and 4 "
                       "and section 986(c) gain or loss are not built."],
            "source": "2025 Schedule K-2 (Form 1120-S) Part IV; i1120s23 (2025) pages 16-18"}


def part4_distributions_k3(rows, shares, *, reviewed, pfic_as_to_shareholder):
    """Each shareholder's Schedule K-3 Part IV from the Part IV rows."""
    base = _fractions(shares)
    if not isinstance(pfic_as_to_shareholder, dict) or set(pfic_as_to_shareholder) != set(base):
        _refuse("Part IV", "K-3 Part IV needs a PFIC-as-to-shareholder yes/no for every shareholder.",
                "Give a PFIC yes or no answer for every shareholder.")
    for sid, value in pfic_as_to_shareholder.items():
        if not isinstance(value, bool):
            _refuse("Part IV", f"Shareholder {sid} needs an explicit yes/no for PFIC-as-to-shareholder.",
                    "Answer the PFIC question for this shareholder.")
    k2 = part4_distributions(rows, reviewed=reviewed)
    k3 = {sid: {"rows": [], "total_h": ZERO, "total_i": ZERO,
                "qualified_dividends": ZERO, "ordinary_dividends": ZERO} for sid in base}
    for src in k2["rows"]:
        e_parts = split_amount(src["e"], base)
        f_parts = split_amount(src["f"], base)
        h_parts = split_amount(src["h"], base)
        i_parts = split_amount(src["i"], base)
        for sid in base:
            if f_parts[sid] > e_parts[sid] or i_parts[sid] > h_parts[sid]:
                _refuse("Part IV", "The shareholders' shares of column (f) or (i) exceed column (e) or (h) "
                                   "after cent rounding; review the allocation.",
                        "Review the shareholder shares and cent rounding.")
            treated_qualified = src["j_qualified"] and not pfic_as_to_shareholder[sid]
            out = k3[sid]
            out["rows"].append({"row": src["row"], "name": src["name"], "id": src["id"], "date": src["date"],
                                "currency": src["currency"], "e": e_parts[sid], "f": f_parts[sid],
                                "g": src["g"], "h": h_parts[sid], "i": i_parts[sid],
                                "j_qualified": src["j_qualified"],
                                "pfic_as_to_shareholder": pfic_as_to_shareholder[sid],
                                "treated_as_qualified": treated_qualified})
            out["total_h"] += h_parts[sid]
            out["total_i"] += i_parts[sid]
            if treated_qualified:
                out["qualified_dividends"] += i_parts[sid]
            else:
                out["ordinary_dividends"] += i_parts[sid]
    for key in ("total_h", "total_i"):
        if sum(k3[sid][key] for sid in base) != k2[key]:
            _refuse("Part IV", f"The Schedules K-3 Part IV {key} don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part V: Section 951(a)(1) and 951A inclusions
# ---------------------------------------------------------------------------

_INC_COLUMNS = ("d", "e", "f", "g", "h", "i", "j", "k", "l", "m", "n")
_INC_ROW_KEYS = {"name", "id", "tax_year_end", "columns"}


def _inc_date(value, label):
    import datetime
    if type(value).__name__ == "date" and not isinstance(value, datetime.datetime):
        return value
    if not isinstance(value, str) or not re.fullmatch(r"\d{8}", value):
        _refuse("Part V", f"{label} must use the format YYYYMMDD (or a date).", "Enter the date as YYYYMMDD.")
    try:
        return datetime.datetime.strptime(value, "%Y%m%d").date()
    except ValueError:
        _refuse("Part V", f"{label} is not a real calendar date.", "Enter a real date as YYYYMMDD.")


def part5_inclusions(*, separate_category, us_source, cfcs, reviewed):
    """Schedule K-2 (Form 1120-S) Part V: section 951(a)(1) and 951A inclusions."""
    if reviewed is not True:
        _refuse("Part V", "Part V requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    category = _text(separate_category, "Part V line a separate category code", "a")
    if not isinstance(us_source, bool):
        _refuse("b", "Part V line b needs an explicit yes/no for U.S.-source income.",
                "Answer yes or no for U.S.-source income.")
    if not isinstance(cfcs, list):
        _refuse("1", "Part V CFC rows must be a list.", "Supply the CFC rows as a list.")
    if len(cfcs) > 11:
        _refuse("Rows A-K", "Part V has rows A through K (at most 11 CFCs); attach a statement for more.",
                "Enter at most 11 CFCs and attach a statement for more.")
    seen, totals, rows = set(), {c: ZERO for c in _INC_COLUMNS}, []
    for n, row in enumerate(cfcs, start=1):
        label = f"Part V CFC row {n}"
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
    return {"separate_category": category, "us_source": us_source, "cfcs": rows,
            "line1_total": totals,
            "review": ["Part V amounts are the entered reviewed aggregate shares; the section 951, section 951A "
                       "and section 960 computations from the CFC are not built."],
            "source": "2025 Schedule K-2 (Form 1120-S) Part V; i1120s23 (2025) pages 17-19"}


def part5_inclusions_k3(*, separate_category, us_source, cfcs, shares, reviewed):
    """Each shareholder's Schedule K-3 Part V from the Schedule K-2 Part V rows."""
    base = _fractions(shares)
    k2 = part5_inclusions(separate_category=separate_category, us_source=us_source, cfcs=cfcs, reviewed=reviewed)
    k3 = {sid: {"separate_category": k2["separate_category"], "us_source": k2["us_source"],
                "cfcs": [], "line1_total": {c: ZERO for c in _INC_COLUMNS}} for sid in base}
    totals = {sid: {c: ZERO for c in _INC_COLUMNS} for sid in base}
    for src in k2["cfcs"]:
        parts = {c: split_amount(src[c], base) for c in _INC_COLUMNS}
        for sid in base:
            row = {"row": src["row"], "name": src["name"], "id": src["id"], "tax_year_end": src["tax_year_end"]}
            row.update({c: parts[c][sid] for c in _INC_COLUMNS})
            k3[sid]["cfcs"].append(row)
            for c in _INC_COLUMNS:
                totals[sid][c] += parts[c][sid]
                k3[sid]["line1_total"][c] += parts[c][sid]
    for c in _INC_COLUMNS:
        if sum(totals[sid][c] for sid in base) != k2["line1_total"][c]:
            _refuse("Part V", f"The Schedules K-3 Part V line 1 column ({c}) don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Part VI: PFIC information
# ---------------------------------------------------------------------------

_PFIC_S1_TEXT = ("address", "tax_year_begin", "tax_year_end", "share_class", "dates_acquired", "election_code")
_PFIC_S1_FLAGS = ("insurance_1297f2", "marketable_stock", "cfc", "income_or_asset_test")
_PFIC_S2_TEXT = ("g", "i", "l")
_PFIC_S2_SIGNED = ("c", "d")
_PFIC_S2_NONNEG = ("e", "f", "h", "j", "k", "m", "n")


def _pfic_rows(rows):
    if not isinstance(rows, list) or not rows or len(rows) > 12:
        _refuse("Part VI", "Part VI takes 1 to 12 PFIC rows (the form's rows A-L); attach a statement for more.",
                "Supply 1 to 12 rows and attach a statement for more.")
    seen, out = set(), []
    for n, row in enumerate(rows, start=1):
        label = f"PFIC row {n}"
        if not isinstance(row, dict) or set(row) != {"name", "id", "section1", "section2"}:
            _refuse("Part VI", f"{label} needs name, id, section1 and section2.",
                    "Give each PFIC name, id, section1 and section2.")
        name = _text(row["name"], f"{label} column (a) name", "a")
        ident = _text(row["id"], f"{label} column (b) EIN or reference ID", "b")
        if ident.upper() in _PLACEHOLDERS:
            _refuse("b", f"{label} column (b) cannot be {ident!r}; enter the EIN or reference ID number.",
                    "Enter the EIN or reference ID number.")
        if (name, ident) in seen:
            _refuse("Part VI", f"{label}: PFIC {name} ({ident}) is listed twice.", "List this PFIC only once.")
        seen.add((name, ident))
        s1 = _mapping(row["section1"], f"{label} section1", "f")
        if set(s1) != set(_PFIC_S1_TEXT) | set(_PFIC_S1_FLAGS) | {"shares_end", "value_end"}:
            _refuse("Part VI", f"{label} section1 needs address, dates, share class, election code, shares_end, "
                               "value_end and the four yes/no flags.",
                    "Supply every Section 1 field for the PFIC row.")
        one = {}
        for k in _PFIC_S1_TEXT:
            one[k] = _text(s1[k], f"{label} section1 {k}", "f")
        for k in _PFIC_S1_FLAGS:
            one[k] = _bool(s1[k], f"{label} section1 {k}", "k")
        for k in ("shares_end", "value_end"):
            one[k] = _amount(s1[k], f"{label} section1 {k}", "h", nonneg=True)
        s2 = _mapping(row["section2"], f"{label} section2", "c")
        expected = set(_PFIC_S2_TEXT) | set(_PFIC_S2_SIGNED) | set(_PFIC_S2_NONNEG)
        if set(s2) != expected:
            _refuse("Part VI", f"{label} section2 needs columns (c)-(n) (dates g, i, l; amounts c, d, e, f, h, j, k, m, n).",
                    "Supply every Section 2 column for the PFIC row.")
        two = {}
        for k in _PFIC_S2_TEXT:
            two[k] = _text(s2[k], f"{label} section2 column ({k})", k, required=False)
        for k in _PFIC_S2_SIGNED:
            two[k] = _amount(s2[k], f"{label} section2 column ({k})", k)
        for k in _PFIC_S2_NONNEG:
            two[k] = _amount(s2[k], f"{label} section2 column ({k})", k, nonneg=True)
        two["o"] = two["m"] - two["n"]
        out.append({"row": chr(ord("A") + n - 1), "name": name, "id": ident, "section1": one, "section2": two})
    return out


def part6_pfic(rows, *, reviewed):
    """Schedule K-2 (Form 1120-S) Part VI: PFIC information, with Section 2 column (o) = (m) - (n)."""
    if reviewed is not True:
        _refuse("Part VI", "Part VI requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    return {"rows": _pfic_rows(rows),
            "review": ["Part VI columns (c)-(o) are entered reviewed CFC/PFIC figures; the Form 8621 QEF, "
                       "mark-to-market and section 1291 computations are not built.",
                       "Column (o) is column (m) minus column (n) as the instructions state."],
            "source": "2025 Schedule K-2 (Form 1120-S) Part VI; i1120s23 (2025) pages 20-23"}


def part6_pfic_k3(rows, shares, *, reviewed):
    """Each shareholder's Schedule K-3 Part VI, with the shareholder's share of Section 2 and (o) = (m) - (n)."""
    base = _fractions(shares)
    k2 = part6_pfic(rows, reviewed=reviewed)
    k3 = {}
    for sid in base:
        out_rows = []
        for src in k2["rows"]:
            s1 = dict(src["section1"])
            for k in ("shares_end", "value_end"):
                s1[k] = split_amount(src["section1"][k], base)[sid]
            s2 = {k: src["section2"][k] for k in _PFIC_S2_TEXT}
            for k in _PFIC_S2_SIGNED + _PFIC_S2_NONNEG:
                s2[k] = split_amount(src["section2"][k], base)[sid]
            s2["o"] = s2["m"] - s2["n"]
            out_rows.append({"row": src["row"], "name": src["name"], "id": src["id"],
                             "section1": s1, "section2": s2})
        k3[sid] = {"rows": out_rows}
    for src, index in zip(k2["rows"], range(len(k2["rows"]))):
        if sum(k3[sid]["rows"][index]["section2"]["o"] for sid in base) != src["section2"]["o"]:
            _refuse("Part VI", "The Schedules K-3 Part VI column (o) don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3, "review": k2["review"], "source": k2["source"]}


# ---------------------------------------------------------------------------
# Part VII: S corporation's interest in foreign corporation income (section 960)
# ---------------------------------------------------------------------------

_S960_GROUPS = ("1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1j", "1k", "1l", "1m", "2", "3", "4")
_S960_UNIT_LINES = {"1a", "1b", "1c", "1d", "1e", "1f", "1g", "1h", "1i", "1j", "3", "4"}
_S960_SINGLE_LINES = {"1k", "1l", "1m", "2"}
_S960_ENTRY_KEYS = {"country", "ii", "iii", "iv", "unit"}


def _section960_entries(line, entries, person):
    if not isinstance(entries, list) or not entries:
        _refuse("Part VII", f"Line {line} needs at least one entry.",
                f"Enter a reviewed Schedule Q figure for line {line}.")
    limit = 2 if line in _S960_UNIT_LINES else 1
    if len(entries) > limit:
        _refuse("Part VII", f"Line {line} allows at most {limit} entries (unit rows) on the 2025 form.",
                f"Enter at most {limit} unit entries on line {line} and attach a statement for more.")
    out = []
    for entry in entries:
        if not isinstance(entry, dict) or not {"country", "ii", "iii", "iv"} <= set(entry) \
                or set(entry) - _S960_ENTRY_KEYS:
            _refuse("Part VII", f"Line {line} entry needs country, ii, iii and iv (and optional unit).",
                    "Supply country, columns (ii)-(iv) and an optional unit label.")
        country = entry["country"]
        if not isinstance(country, str) or not _CODE.fullmatch(country):
            _refuse("Part VII", f"Line {line} needs a two-letter country code from IRS.gov/CountryCodes (or US).",
                    "Enter the two-letter country code.")
        vals = {"country": country, "unit": entry.get("unit", "")}
        if vals["unit"] is not None and not isinstance(vals["unit"], str):
            _refuse("Part VII", f"Line {line} unit label must be text.", "Enter the unit label as text.")
        vals["ii"] = _amount(entry["ii"], f"Part VII line {line} column (ii)", "ii")
        vals["iii"] = _amount(entry["iii"], f"Part VII line {line} column (iii)", "iii")
        vals["iv"] = _amount(entry["iv"], f"Part VII line {line} column (iv)", "iv", nonneg=True)
        out.append(vals)
    return out


def _section960_build(*, cfc_id, separate_category, passive_grouping, lines, reviewed):
    if reviewed is not True:
        _refuse("Part VII", "Part VII requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    ident = _text(cfc_id, "Part VII line A CFC EIN or reference ID", "A")
    if ident.upper() in _PLACEHOLDERS:
        _refuse("A", f"Part VII line A cannot be {ident!r}; enter the EIN or reference ID number.",
                "Enter the EIN or reference ID number.")
    cat = _text(separate_category, "Part VII line B separate category code", "B")
    if cat not in ("PAS", "GEN", "901j"):
        _refuse("B", "Part VII line B separate category code must be PAS, GEN or 901j (the 2025 instructions' codes).",
                "Enter PAS, GEN or 901j.")
    if not isinstance(passive_grouping, str):
        _refuse("C", "Part VII line C passive grouping must be i, ii, iii, iv or blank.", "Enter i, ii, iii, iv or blank.")
    passive_grouping = passive_grouping.strip()
    if cat == "PAS" and passive_grouping not in ("i", "ii", "iii", "iv"):
        _refuse("C", "With PAS on line B, line C needs the Reg. 1.904-4(c) grouping i, ii, iii or iv.",
                "Enter i, ii, iii or iv.")
    if cat != "PAS" and passive_grouping:
        _refuse("C", "Line C passive grouping applies only when line B is PAS.", "Leave line C blank.")
    if not isinstance(lines, dict) or not set(lines):
        _refuse("1", "Part VII needs at least one line from 1a-1m, 2, 3 or 4.",
                "Supply the reviewed line entries.")
    unknown = set(lines) - set(_S960_GROUPS)
    if unknown:
        _refuse("1", "Unknown Part VII line(s): " + ", ".join(sorted(unknown)) + ".",
                "Use lines 1a-1m, 2, 3 or 4.")
    out = {}
    for line in _S960_GROUPS:
        if line not in lines:
            continue
        entries = _section960_entries(line, lines[line], "shareholder")
        total = {k: sum((x[k] for x in entries), ZERO) for k in ("ii", "iii", "iv")}
        out[line] = {"entries": entries, "total": total}
    line5 = {k: sum((out[line]["total"][k] for line in out), ZERO) for k in ("ii", "iii", "iv")}
    return {"cfc_id": ident, "separate_category": cat, "passive_grouping": passive_grouping,
            "lines": out, "line5": line5,
            "review": ["Part VII uses Schedule Q (Form 5471) figures entered by the reviewer; Schedule Q and "
                       "the section 960(a)/(d) deemed-paid computation are not built.",
                       "PTEP groups are not reported in Part VII.",
                       "Line 5 is the total of lines 1a-1m, 2, 3 and 4 for each amount column."],
            "source": "2025 Schedule K-2 (Form 1120-S) Part VII; i1120s23 (2025) pages 23-26"}


def part7_section960(*, cfc_id, separate_category, passive_grouping="", lines, reviewed):
    """Schedule K-2 (Form 1120-S) Part VII section 960 information, with line 5 total."""
    return _section960_build(cfc_id=cfc_id, separate_category=separate_category,
                             passive_grouping=passive_grouping, lines=lines, reviewed=reviewed)


def part7_section960_k3(*, cfc_id, separate_category, passive_grouping="", lines, shares, reviewed):
    """Each shareholder's Schedule K-3 Part VII with the shareholder's share of every entry."""
    base = _fractions(shares)
    k2 = _section960_build(cfc_id=cfc_id, separate_category=separate_category,
                           passive_grouping=passive_grouping, lines=lines, reviewed=reviewed)
    per = {sid: {} for sid in base}
    for line, result in k2["lines"].items():
        for sid in base:
            per[sid][line] = []
        for entry in result["entries"]:
            parts = {k: split_amount(entry[k], base) for k in ("ii", "iii", "iv")}
            for sid in base:
                per[sid][line].append({"country": entry["country"], "unit": entry["unit"],
                                       "ii": str(parts["ii"][sid]), "iii": str(parts["iii"][sid]),
                                       "iv": str(parts["iv"][sid])})
    k3 = {sid: _section960_build(cfc_id=cfc_id, separate_category=separate_category,
                                 passive_grouping=passive_grouping, lines=per[sid], reviewed=reviewed)
          for sid in base}
    for line in k2["lines"]:
        for col in ("ii", "iii", "iv"):
            if sum(k3[sid]["lines"][line]["total"][col] for sid in base) != k2["lines"][line]["total"][col]:
                _refuse("Part VII", f"The Schedules K-3 Part VII line {line} column ({col}) don't add up to Schedule K-2.",
                        "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    for col in ("ii", "iii", "iv"):
        if sum(k3[sid]["line5"][col] for sid in base) != k2["line5"][col]:
            _refuse("Part VII", f"The Schedules K-3 Part VII line 5 column ({col}) don't add up to Schedule K-2.",
                    "Check the shareholder shares so the Schedules K-3 add up to Schedule K-2.")
    return {"k2": k2, "k3": k3}


# ---------------------------------------------------------------------------
# Whole-schedule builders for the adapters
# ---------------------------------------------------------------------------

PART_KEYS = ("part2", "part3", "part4", "part5", "part6", "part7")


def _part3_k2(part3, part2_result, category_code):
    if not isinstance(part3, dict) or not part3 or set(part3) - {"section1", "section2", "section3"}:
        _refuse("Part III", "Part III needs section1, section2 and/or section3.",
                "Supply the Part III sections as a JSON object.")
    out = {}
    if "section1" in part3:
        s1 = _mapping(part3["section1"], "Part III section1", "Section 1")
        if part2_result is None:
            _refuse("Part III Section 1", "Part III Section 1 needs Part II to check the line 32 tie.",
                    "Include Part II inputs with Part III Section 1 (line 32 may be 0.00).")
        if "32" in part2_result["lines"]:
            target = part2_result["lines"]["32"]["total"]["g"]
        else:
            target = ZERO
        out["section1"] = part3_section1(
            gross_receipts=s1.get("gross_receipts", []), rd_us=s1.get("rd_us", []),
            rd_foreign=s1.get("rd_foreign", []), part2_line32_total=target, reviewed=True)
    if "section2" in part3:
        s2 = _mapping(part3["section2"], "Part III section2", "Section 2")
        out["section2"] = part3_section2(columns=s2.get("columns"), reviewed=True)
    if "section3" in part3:
        s3 = _mapping(part3["section3"], "Part III section3", "Section 3")
        out["section3"] = part3_section3(s3, category_code=category_code)
    return out


def build_k2(data, *, reviewed):
    """Build the requested Schedule K-2 (Form 1120-S) parts from one reviewed input mapping.

    data keys: part2, part3, part4, part5, part6, part7 and optional category_code.
    Returns each built part plus "review" (the combined review notes) and "source".
    """
    if reviewed is not True:
        _refuse("Calculate", "Schedule K-2 (Form 1120-S) requires an explicitly reviewed input set.",
                "Review the inputs and mark the set reviewed.")
    if not isinstance(data, dict) or not data:
        _refuse("Calculate", "Enter the Schedule K-2 (Form 1120-S) inputs in answers.",
                "Supply part2, part3, part4, part5, part6 or part7 inputs.")
    unknown = set(data) - set(PART_KEYS) - {"category_code"}
    if unknown:
        _refuse("Calculate", "Unknown Schedule K-2 input key(s): " + ", ".join(sorted(unknown)) + ".",
                "Use part2, part3, part4, part5, part6, part7 or category_code.")
    if not set(data) & set(PART_KEYS):
        _refuse("Calculate", "Supply at least one Schedule K-2 part (part2 through part7).",
                "Supply at least one part input.")
    category_code = data.get("category_code")
    result = {}
    reviews = []
    p2 = None
    if "part2" in data:
        p2 = part2(data["part2"], category_code=category_code)
        result["part2"] = p2
        reviews += p2["review"]
    if "part3" in data:
        p3 = _part3_k2(data["part3"], p2, category_code)
        result["part3"] = p3
        for section in p3.values():
            reviews += section.get("review", [])
    if "part4" in data:
        p4 = part4_distributions(data["part4"], reviewed=True)
        result["part4"] = p4
        reviews += p4["review"]
    if "part5" in data:
        p5d = _mapping(data["part5"], "Part V inputs", "Part V")
        p5 = part5_inclusions(separate_category=p5d.get("separate_category"), us_source=p5d.get("us_source"),
                              cfcs=p5d.get("cfcs"), reviewed=True)
        result["part5"] = p5
        reviews += p5["review"]
    if "part6" in data:
        p6 = part6_pfic(data["part6"], reviewed=True)
        result["part6"] = p6
        reviews += p6["review"]
    if "part7" in data:
        p7d = _mapping(data["part7"], "Part VII inputs", "Part VII")
        p7 = part7_section960(cfc_id=p7d.get("cfc_id"), separate_category=p7d.get("separate_category"),
                              passive_grouping=p7d.get("passive_grouping", ""), lines=p7d.get("lines"),
                              reviewed=True)
        result["part7"] = p7
        reviews += p7["review"]
    result["review"] = reviews
    result["source"] = SOURCE
    return result


def build_k3(data, *, shares, reviewed, special=None, pfic_as_to_shareholder=None, inputs=None):
    """Build Schedule K-2 and every shareholder's Schedule K-3 (Form 1120-S) parts.

    data: the same input mapping as build_k2. shares: {shareholder_id: {numerator, denominator}}.
    special: optional {"part2": {line: shares}} special allocations.
    pfic_as_to_shareholder: {shareholder_id: bool}; required when part4 is present.
    inputs: optional already-parsed Schedule K-2 result (the adapter passes data only; internal use).
    """
    if reviewed is not True:
        _refuse("Calculate", "Schedules K-2 and K-3 (Form 1120-S) require an explicitly reviewed input set.",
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
    if not isinstance(data, dict) or not data:
        _refuse("Calculate", "Enter the Schedule K-2/K-3 (Form 1120-S) inputs in answers.",
                "Supply part2, part3, part4, part5, part6 or part7 inputs.")
    unknown = set(data) - set(PART_KEYS) - {"category_code"}
    if unknown:
        _refuse("Calculate", "Unknown Schedule K-3 input key(s): " + ", ".join(sorted(unknown)) + ".",
                "Use part2, part3, part4, part5, part6, part7 or category_code.")
    if not set(data) & set(PART_KEYS):
        _refuse("Calculate", "Supply at least one Schedule K-2/K-3 part (part2 through part7).",
                "Supply at least one part input.")
    k2 = build_k2(data, reviewed=True)
    k3_parts = {sid: {} for sid in base}
    k3_part2 = {}
    if "part2" in data:
        split = part2_k3(data["part2"], shares, category_code=data.get("category_code"),
                         special=special.get("part2"))
        k2["part2"] = split["k2"]
        k3_part2 = split["k3"]
        for sid in base:
            k3_parts[sid]["part2"] = k3_part2[sid]
    if "part3" in data:
        part3 = data["part3"]
        if not isinstance(part3, dict) or not part3 or set(part3) - {"section1", "section2", "section3"}:
            _refuse("Part III", "Part III needs section1, section2 and/or section3.",
                    "Supply the Part III sections as a JSON object.")
        for sid in base:
            k3_parts[sid]["part3"] = {}
        if "section1" in part3:
            s1 = _mapping(part3["section1"], "Part III section1", "Section 1")
            if "part2" not in data:
                _refuse("Part III Section 1", "Part III Section 1 K-3 needs Part II inputs to check each K-3 line 32 tie.",
                        "Include Part II inputs with Part III Section 1.")
            line32 = {sid: k3_part2[sid]["lines"]["32"]["total"]["g"] if "32" in k3_part2[sid]["lines"]
                      else ZERO for sid in base}
            k2_line32 = (k2["part2"]["lines"]["32"]["total"]["g"]
                         if "part2" in k2 and "32" in k2["part2"]["lines"] else ZERO)
            split = part3_section1_k3(
                {"gross_receipts": s1.get("gross_receipts", []), "rd_us": s1.get("rd_us", []),
                 "rd_foreign": s1.get("rd_foreign", [])}, shares, k2_line32_total=k2_line32,
                line32_by_shareholder=line32)
            # The K-2 section 1 was already built; keep its exact result.
            for sid in base:
                k3_parts[sid]["part3"]["section1"] = split["k3"][sid]
        if "section2" in part3:
            split = part3_section2_k3(part3["section2"], shares)
            for sid in base:
                k3_parts[sid]["part3"]["section2"] = split["k3"][sid]
        if "section3" in part3:
            split = part3_section3_k3(part3["section3"], shares, category_code=data.get("category_code"))
            for sid in base:
                k3_parts[sid]["part3"]["section3"] = split["k3"][sid]
    if "part4" in data:
        split = part4_distributions_k3(data["part4"], shares, reviewed=True,
                                       pfic_as_to_shareholder=pfic_as_to_shareholder)
        k2["part4"] = split["k2"]
        for sid in base:
            k3_parts[sid]["part4"] = split["k3"][sid]
    if "part5" in data:
        p5d = _mapping(data["part5"], "Part V inputs", "Part V")
        split = part5_inclusions_k3(separate_category=p5d.get("separate_category"), us_source=p5d.get("us_source"),
                                    cfcs=p5d.get("cfcs"), shares=shares, reviewed=True)
        k2["part5"] = split["k2"]
        for sid in base:
            k3_parts[sid]["part5"] = split["k3"][sid]
    if "part6" in data:
        split = part6_pfic_k3(data["part6"], shares, reviewed=True)
        k2["part6"] = split["k2"]
        for sid in base:
            k3_parts[sid]["part6"] = split["k3"][sid]
    if "part7" in data:
        p7d = _mapping(data["part7"], "Part VII inputs", "Part VII")
        split = part7_section960_k3(cfc_id=p7d.get("cfc_id"), separate_category=p7d.get("separate_category"),
                                    passive_grouping=p7d.get("passive_grouping", ""), lines=p7d.get("lines"),
                                    shares=shares, reviewed=True)
        k2["part7"] = split["k2"]
        for sid in base:
            k3_parts[sid]["part7"] = split["k3"][sid]
    return {"k2": k2, "k3": k3_parts, "shares": shares, "review": k2["review"], "source": SOURCE}
