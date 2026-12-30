"""Schedule K-2/K-3 (Form 1065) 2025: unbuilt parts and the Form 1118 Schedule D deemed-paid arithmetic.

Sources (pinned, verified against data/irs-2025-pdf-sha256.json):
- Schedule K-2 (Form 1065) 2025: f1065sk2--2025.pdf pages 12-19 (Parts VII-XII).
- Schedule K-3 (Form 1065) 2025: f1065sk3--2025.pdf pages 13-21 (Parts VII-XIII).
- Partnership Instructions for Schedules K-2 and K-3 (Form 1065) (2025),
  i1065s23--2025.pdf pages 27-44.
- Partner's Instructions for Schedule K-3 (Form 1065) (2025),
  i1065sk3--2025.pdf pages 13-21.
- Instructions for Form 1118 (Rev. December 2025), i1118--2025.pdf pages 18-19, and
  Form 1118 (Rev. December 2025) f1118--2025.pdf page 4 (Schedule D).

What is computed here (printed arithmetic only; classification and eligibility remain reviewed
entries):
- Part VII (PFIC), Section 2, column (o) = column (m) amount realized minus column (n) tax basis
  (i1065s23 page 31). Applies to K-2 and to the partner's K-3 amounts.
- Part VIII (section 960), K-2: each income-group line total is the sum of its unit rows (the
  form labels the line "(total)" above "(1) Unit" and "(2) Unit"); line 5 Total sums the line
  totals for columns (ii), (iii) and (iv). K-3 Part VIII shares: column (ii) partner's share of
  net income is split from K-2 by the partner shares; columns (iii) CFC total net income and
  (iv) CFC current year foreign taxes repeat the K-2 amounts (Example 7, i1065sk3 pages 16-17).
- Form 1118 Schedule D, section 960(d): Part I column 7 = column 5 / column 6, column 9 =
  column 7 x column 8, and Part I totals sum columns 5 and 9; Part II column 2 = column 1 /
  Part I column 5 total, column 3 = Part I column 9 total x column 2, and column 4 = column 3
  x 80% (f1118 page 4; i1118 pages 18-19).
- Part IX (BEAT), K-2: Section 1 lines 1-4 column (c) = column (a) minus column (b) (i1065s23
  page 36); Section 2 line 19, column (c) = sum of lines 7 through 16, column (c), minus line
  17 and line 18, column (c) (printed form page 16). Worksheet B helper: per payment,
  column D = treaty-reduced rate / 30% rounded to 4 decimals, column E = benefit x column D,
  and line 18, column (c) is the sum of column E (i1065s23 page 38).
- Part X (foreign partner), K-2/K-3: Section 1 line 21 = sum of lines 1 through 20 per column;
  Section 2 line 24 = sum of lines 1 through 23 per column; line 25 = line 21 minus line 24
  per column (printed form pages 16-18). Section 3 line 1a = Section 1 line 21 columns (c) plus
  (d); line 1b = Section 1 line 21 column (a) (i1065s23 page 42).
- Part XI (section 871(m) covered partnerships), K-2/K-3: line 3(e) total = (c) dividends plus
  (d) dividend equivalents for each allocation period; the instructions require the columns
  and the total to be reported to four decimal places, rounding up any excess (i1065s23 page
  43).
- Part XII (section 871(m) QDD tax liability), K-2/K-3: column (c) = column (a) x column (b)
  (i1065s23 page 43); line 6 = total of the line 5 income-type amounts 5a-5g.

Not built here (fail closed; nothing is guessed):
- No partner-sharing of Part VII PFIC columns: K-3 column (n) includes partner-specific basis
  adjustments, and the pinned instructions give no single allocation ratio for these rows.
- No Form 8992/8993/8991/1118 Schedule H computation, no Part VII elections, no section 960(d)
  computation beyond the Schedule D arithmetic above, no section 960(d)(4) disallowance
  worksheet, and no Part IX Worksheet A/Worksheet B partner-by-partner allocation beyond the
  printed line 18 formula.
- Section 3 lines 2-8 of Part X and Section 4 reserved lines are not computed (entered only).
"""
from __future__ import annotations

from decimal import Decimal, ROUND_CEILING, ROUND_HALF_UP, localcontext
import re

from taxora.diagnostics import refuse
from taxora.k2_part2 import ZERO, _fractions, split
from taxora.money import CENT, arithmetic_context

P7_SOURCE = ("2025 Schedule K-2 (Form 1065) Part VII pages 12-13; Schedule K-3 pages 13-14; "
             "i1065s23 (2025) pages 27-32 and 31 (column (o))")
P8_SOURCE = ("2025 Schedule K-2 (Form 1065) Part VIII pages 14-15; Schedule K-3 pages 15-16; "
             "i1065s23 (2025) pages 31-34; i1065sk3 (2025) pages 16-17 Example 7")
P9_SOURCE = ("2025 Schedule K-2 (Form 1065) Part IX pages 15-16; i1065s23 (2025) pages 35-38 "
             "(Worksheet B on page 38)")
P10_SOURCE = ("2025 Schedule K-2 (Form 1065) Part X pages 16-18; Schedule K-3 pages 17-20; "
              "i1065s23 (2025) pages 38-42 and i1065sk3 (2025) pages 19-20")
P11_SOURCE = ("2025 Schedule K-2 (Form 1065) Part XI page 19; Schedule K-3 page 20; "
              "i1065s23 (2025) page 43")
P12_SOURCE = ("2025 Schedule K-2 (Form 1065) Part XII page 19; Schedule K-3 page 20; "
              "i1065s23 (2025) pages 43-44")
SCHEDULE_D_SOURCE = ("Form 1118 (Rev. December 2025) Schedule D page 4; Instructions for Form 1118 "
                     "(Rev. December 2025) pages 18-19; i1065sk3 (2025) pages 16-17")

_COUNTRY = re.compile(r"[A-Z]{2}")
_DECIMAL = re.compile(r"-?(?:0|[1-9][0-9]{0,14})(?:\.[0-9]+)?")
_FOUR = Decimal("0.0001")


def _need_reviewed(form, reviewed):
    if reviewed is not True:
        raise refuse(form, "Calculate", "This calculation requires an explicitly reviewed input set.",
                     "Review the entries and mark the input set reviewed.")


def _dec(value, label, *, form, signed=False, places=2, line="Calculate"):
    """Exact decimal value from a string, integer or Decimal; at most `places` decimals."""
    if isinstance(value, Decimal):
        d = value
    elif type(value) is int:
        d = Decimal(value)
    elif isinstance(value, str):
        text = value.strip()
        if not _DECIMAL.fullmatch(text):
            raise refuse(form, line, f"{label} must be an exact decimal number.",
                         f"Enter {label} as a number such as 0.00.")
        d = Decimal(text)
    else:
        raise refuse(form, line, f"{label} must be an exact decimal number.",
                     f"Enter {label} as a number such as 0.00.")
    if not d.is_finite():
        raise refuse(form, line, f"{label} must be a finite number.", f"Enter {label} as a finite number.")
    if not signed and d < 0:
        raise refuse(form, line, f"{label} cannot be negative.", f"Enter zero or more for {label}.")
    if -d.as_tuple().exponent > places:
        raise refuse(form, line, f"{label} cannot have more than {places} decimal places.",
                     f"Enter {label} with at most {places} decimal places.")
    return d


def _money(value, label, *, form, signed=False, line="Calculate"):
    return _dec(value, label, form=form, signed=signed, places=2, line=line)


def _country(value, label, *, form):
    if type(value) is not str or not _COUNTRY.fullmatch(value) or value in ("OC", "XX"):
        raise refuse(form, label,
                     f"{label} must be a two-letter country code from IRS.gov/CountryCodes (not OC or XX).",
                     "Enter a two-letter country code, for example US or AA.")
    return value


# ---------------------------------------------------------------------------
# Part VII (PFIC), column (o)
# ---------------------------------------------------------------------------

def pfic_disposition_rows(rows, *, reviewed):
    """Part VII Section 2 rows: compute column (o) = column (m) minus column (n).

    rows is a list of mappings with optional ``item`` and ``name`` and with either both
    ``amount_realized`` (column (m)) and ``tax_basis`` (column (n)) or neither (then no
    disposition and no column (o) value is made). The partner's K-3 column (n) basis may
    include partner-specific adjustments (i1065s23 page 31 note), so basis stays an entry.
    """
    form = "Schedule K-2/K-3 (Form 1065) Part VII"
    _need_reviewed(form, reviewed)
    if not isinstance(rows, (list, tuple)):
        raise refuse(form, "2", "Part VII Section 2 rows must be a list.",
                     "Give each PFIC row as a mapping.")
    out, review = [], []
    allowed = {"item", "name", "amount_realized", "tax_basis", "note"}
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise refuse(form, "2", f"Part VII row {index} must be a mapping.",
                         "Give the PFIC row as a mapping.")
        unknown = set(row) - allowed
        if unknown:
            raise refuse(form, "2", f"Part VII row {index} has unknown key(s): {', '.join(sorted(unknown))}.",
                         "Remove keys that are not listed PFIC row fields.")
        m, n = row.get("amount_realized"), row.get("tax_basis")
        item = row.get("item")
        label = f"PFIC row {item or index}"
        if (m is None or m == "") and (n is None or n == ""):
            out.append(dict(row))
            continue
        if m is None or m == "" or n is None or n == "":
            raise refuse(form, "2", f"{label}: enter both column (m) amount realized and column (n) tax basis.",
                         "Enter both amounts, or leave both blank when there was no disposition.")
        m_value = _money(m, f"{label} column (m) amount realized", form=form)
        n_value = _money(n, f"{label} column (n) tax basis", form=form)
        out.append({**row, "amount_realized": m_value, "tax_basis": n_value,
                    "gain_loss": m_value - n_value})
    review.append("Part VII column (o) equals column (m) minus column (n) (i1065s23 page 31); "
                  "K-3 column (n) includes partner-specific basis adjustments.")
    return {"rows": out, "review": review, "source": P7_SOURCE}


# ---------------------------------------------------------------------------
# Part VIII (section 960) and Form 1118 Schedule D (section 960(d))
# ---------------------------------------------------------------------------

_P8_KEYS = ("share_net_income", "cfc_total_net_income", "current_year_taxes")
_P8_SUBLINES = ("a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", "l", "m")
_P8_FORM = "Schedule K-2/K-3 (Form 1065) Part VIII"


def _p8_values(row, label, *, line):
    return {
        "share_net_income": _money(row["share_net_income"], f"{label} column (ii) share of net income",
                                   form=_P8_FORM, signed=True, line=line),
        "cfc_total_net_income": _money(row["cfc_total_net_income"], f"{label} column (iii) CFC total net income",
                                       form=_P8_FORM, signed=True, line=line),
        "current_year_taxes": _money(row["current_year_taxes"], f"{label} column (iv) current year taxes",
                                     form=_P8_FORM, line=line),
    }


def _p8_units(rows, label, *, line):
    if not isinstance(rows, (list, tuple)):
        raise refuse(_P8_FORM, line, f"{label} must be a list of unit rows.",
                     "Give each unit row as a mapping with unit, country and the three columns.")
    units = []
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            raise refuse(_P8_FORM, line, f"{label} unit row {index} must be a mapping.",
                         "Give the unit row as a mapping.")
        expected = {"unit", "country", *_P8_KEYS}
        if set(row) != expected:
            raise refuse(_P8_FORM, line,
                         f"{label} unit row {index} needs exactly unit, country, share_net_income, "
                         "cfc_total_net_income and current_year_taxes.",
                         "Supply every listed field and no others.")
        unit = row["unit"]
        if type(unit) is not str or not unit.strip():
            raise refuse(_P8_FORM, line, f"{label} unit row {index} needs a unit name.",
                         "Enter the unit name.")
        country = _country(row["country"], f"{label} unit row {index} country", form=_P8_FORM)
        units.append({"unit": unit.strip(), "country": country,
                      **_p8_values(row, f"{label} unit row {index}", line=line)})
    if not units:
        raise refuse(_P8_FORM, line, f"{label} needs at least one unit row.",
                     "Enter a unit row or leave the line out.")
    return units


def _p8_total(units):
    return {key: sum((u[key] for u in units), ZERO) for key in _P8_KEYS}


def _p8_build(data, *, line="5"):
    form = _P8_FORM
    if not isinstance(data, dict):
        raise refuse(form, line, "Part VIII inputs must be a mapping.",
                     "Give Part VIII as an object with line1, and optional line2, line3 and line4.")
    unknown = set(data) - {"line1", "line2", "line3", "line4"}
    if unknown:
        raise refuse(form, line, f"Unknown Part VIII input key(s): {', '.join(sorted(unknown))}.",
                     "Use only line1, line2, line3 and line4.")
    if not data:
        raise refuse(form, "a", "Part VIII needs at least one line.",
                     "Give line1 with at least one subline a-m, or line2, line3 or line4.")
    lines, totals, review = {}, [], []
    line1 = data.get("line1")
    if line1 is not None:
        if not isinstance(line1, dict) or not line1:
            raise refuse(form, "1", "Part VIII line1 must map at least one subline a-m to unit rows.",
                         "Give line1 as {subline: [unit rows]}.")
        unknown = set(line1) - set(_P8_SUBLINES)
        if unknown:
            raise refuse(form, "1", f"Unknown Part VIII line 1 subline(s): {', '.join(sorted(unknown))}.",
                         "Use sublines a through m.")
        for sub in _P8_SUBLINES:
            if sub not in line1:
                continue
            key, label = f"1{sub}", f"line 1{sub}"
            units = _p8_units(line1[sub], label, line=label)
            if len(units) > 2:
                review.append(f"{label} has {len(units)} unit rows; the printed form has two unit rows "
                              "per line, so attach an expansion statement (i1065s23 page 34).")
            total = _p8_total(units)
            lines[key] = {"units": units, "total": total}
            totals.append(total)
    line2 = data.get("line2")
    if line2 is not None:
        if not isinstance(line2, dict) or set(line2) != {"country", *_P8_KEYS}:
            raise refuse(form, "2", "Part VIII line 2 needs country, share_net_income, "
                         "cfc_total_net_income and current_year_taxes.",
                         "Supply every listed field for line 2.")
        country = _country(line2["country"], "line 2 country", form=form)
        row = {"country": country, **_p8_values(line2, "line 2", line="2")}
        lines["2"] = {"row": row, "total": {k: row[k] for k in _P8_KEYS}}
        totals.append(lines["2"]["total"])
    for number in ("3", "4"):
        rows = data.get(f"line{number}")
        if rows is None:
            continue
        units = _p8_units(rows, f"line {number}", line=number)
        if len(units) > 2:
            review.append(f"line {number} has {len(units)} unit rows; attach an expansion statement.")
        total = _p8_total(units)
        lines[number] = {"units": units, "total": total}
        totals.append(total)
    line5 = {key: sum((t[key] for t in totals), ZERO) for key in _P8_KEYS}
    review.append("Part VIII line 5 Total sums lines 1 through 4 for columns (ii), (iii) and (iv); "
                  "don't enter a country on line 5 (i1065s23 page 32).")
    return {"lines": lines, "5": line5, "review": review, "source": P8_SOURCE}


def part8_960(data, *, reviewed):
    """Schedule K-2 Part VIII (section 960) line totals and line 5 Total."""
    _need_reviewed(_P8_FORM, reviewed)
    return _p8_build(data)


def part8_schedules_k3(data, shares, *, reviewed):
    """Schedule K-2 Part VIII and each partner's Schedule K-3 Part VIII.

    Column (ii) is each partner's share of the CFC net income, split by the partner shares
    with largest remainders so the K-3 column (ii) add back to K-2. Columns (iii) and (iv)
    are the CFC's total net income and current year taxes; they repeat the K-2 amounts on
    each K-3 and are not split (Example 7, i1065sk3 pages 16-17).
    """
    _need_reviewed(_P8_FORM, reviewed)
    base = _fractions(shares)
    k2 = _p8_build(data)
    per = {pid: {} for pid in base}
    # Rebuild a per-partner K-2 shaped input from the validated K-2 rows.
    if "line1" in data:
        for sub in _P8_SUBLINES:
            key = f"1{sub}"
            if key not in k2["lines"]:
                continue
            split_rows = {pid: [] for pid in base}
            for unit in k2["lines"][key]["units"]:
                parts = split(unit["share_net_income"], base)
                for pid in base:
                    split_rows[pid].append({**unit, "share_net_income": str(parts[pid])})
            for pid in base:
                per[pid].setdefault("line1", {})[sub] = split_rows[pid]
    if "2" in k2["lines"]:
        row = k2["lines"]["2"]["row"]
        parts = split(row["share_net_income"], base)
        for pid in base:
            per[pid]["line2"] = {**row, "share_net_income": str(parts[pid])}
    for number in ("3", "4"):
        if number not in k2["lines"]:
            continue
        split_rows = {pid: [] for pid in base}
        for unit in k2["lines"][number]["units"]:
            parts = split(unit["share_net_income"], base)
            for pid in base:
                split_rows[pid].append({**unit, "share_net_income": str(parts[pid])})
        for pid in base:
            per[pid][f"line{number}"] = split_rows[pid]
    k3 = {pid: _p8_build(values) for pid, values in per.items()}
    for pid, result in k3.items():
        line_sum = sum((entry["total"]["share_net_income"] for entry in result["lines"].values()), ZERO)
        if result["5"]["share_net_income"] != line_sum:
            raise refuse(_P8_FORM, "5", f"K-3 part for {pid} does not add up to its line 5 total.",
                         "Check the partner shares.")
    if sum((k3[pid]["5"]["share_net_income"] for pid in base), ZERO) != k2["5"]["share_net_income"]:
        raise refuse(_P8_FORM, "5", "The Schedules K-3 column (ii) do not add up to Schedule K-2.",
                     "Check the partner shares so the Schedules K-3 add up to K-2.")
    review = list(k2["review"])
    review.append("K-3 Part VIII columns (iii) and (iv) repeat the CFC totals on every partner's "
                  "K-3; they are not shared and do not add across partners (Example 7).")
    return {"k2": k2, "k3": k3, "review": review, "source": P8_SOURCE}


def schedule_d_960d(*, rows, gilti_inclusion, reviewed):
    """Form 1118 Schedule D: section 960(d) deemed paid from tested income rows.

    rows: list of mappings with tested_income_share (Part I column 5), cfc_tested_income
    (column 6) and cfc_tested_foreign_taxes (column 8), plus optional name, ein, tax_year_end,
    country and functional_currency (kept as entered). gilti_inclusion is Part II column 1
    (the section 951A inclusion).
    """
    form = "Form 1118 Schedule D"
    _need_reviewed(form, reviewed)
    if not isinstance(rows, (list, tuple)) or not rows:
        raise refuse(form, "1", "Schedule D Part I needs at least one CFC tested income row.",
                     "Enter the CFC tested income rows from Form 8992 and Schedule Q (Form 5471).")
    allowed = {"name", "ein", "tax_year_end", "country", "functional_currency",
               "tested_income_share", "cfc_tested_income", "cfc_tested_foreign_taxes"}
    out_rows, total5, total9 = [], ZERO, ZERO
    with localcontext(arithmetic_context()):
        for index, row in enumerate(rows, 1):
            if not isinstance(row, dict):
                raise refuse(form, "1", f"Schedule D row {index} must be a mapping.",
                             "Give the tested income row as a mapping.")
            unknown = set(row) - allowed
            if unknown:
                raise refuse(form, "1", f"Schedule D row {index} has unknown key(s): "
                             f"{', '.join(sorted(unknown))}.", "Remove unknown keys.")
            missing = [k for k in ("tested_income_share", "cfc_tested_income", "cfc_tested_foreign_taxes")
                       if k not in row]
            if missing:
                raise refuse(form, "1", f"Schedule D row {index} is missing: {', '.join(missing)}.",
                             "Enter columns 5, 6 and 8 for each CFC row.")
            c5 = _money(row["tested_income_share"], f"row {index} column 5 tested income share", form=form)
            c6 = _money(row["cfc_tested_income"], f"row {index} column 6 CFC tested income", form=form)
            c8 = _money(row["cfc_tested_foreign_taxes"], f"row {index} column 8 tested foreign taxes", form=form)
            if c6 <= 0:
                raise refuse(form, "6", f"Schedule D row {index} column 6 must be above zero to divide by.",
                             "Do not report a tested loss; enter the CFC's tested income.")
            if c5 > c6:
                raise refuse(form, "5", f"Schedule D row {index} column 5 is more than column 6.",
                             "The pro rata share of tested income cannot exceed the CFC's tested income.")
            c7 = c5 / c6
            c9 = (c7 * c8).quantize(CENT, rounding=ROUND_HALF_UP)
            total5 += c5
            total9 += c9
            out_rows.append({**{k: row[k] for k in row if k in
                                ("name", "ein", "tax_year_end", "country", "functional_currency")},
                             "5": c5, "6": c6, "7": c7, "8": c8, "9": c9})
        gilti = _money(gilti_inclusion, "Part II column 1 section 951A inclusion", form=form)
        if total5 <= 0:
            raise refuse(form, "5", "Schedule D Part I column 5 total must be above zero.",
                         "Enter the tested income shares; a zero denominator cannot give an inclusion percentage.")
        c2 = gilti / total5
        c3 = (total9 * c2).quantize(CENT, rounding=ROUND_HALF_UP)
        c4 = (c3 * Decimal("0.80")).quantize(CENT, rounding=ROUND_HALF_UP)
    review = [
        "Schedule D column 7 is column 5 divided by column 6; column 9 is column 7 times "
        "column 8; column 4 is column 3 times 80% (0.80) (f1118 page 4; i1118 pages 18-19).",
        "The section 951A inclusion in Part II column 1 is a reviewed entry from Form 8992; "
        "the tested income and tested foreign income taxes are reviewed entries from the CFC's "
        "Form 8992 schedule and Schedule Q (Form 5471).",
    ]
    return {"part1": out_rows, "part1_totals": {"5": total5, "9": total9},
            "part2": {"1": gilti, "2": c2, "3": c3, "4": c4},
            "review": review, "source": SCHEDULE_D_SOURCE}


# ---------------------------------------------------------------------------
# Part IX (BEAT)
# ---------------------------------------------------------------------------

_P9_FORM = "Schedule K-2 (Form 1065) Part IX"
P9_LINES = ("7", "8", "9", "10a", "10b", "11", "12", "13", "14a", "14b", "15", "16")
P9_RESERVED = ("6", "20", "21", "22")


def part9_line18_worksheet_b(rows, *, reviewed):
    """Part IX Section 2 line 18, column (c), from the Worksheet B columns.

    rows: list of mappings with ``benefit`` (amount of base erosion tax benefit), and
    ``treaty_rate_percent`` (the treaty-reduced withholding rate as a percent, for example
    "15" for 15%). Column D is the rate divided by 30% (0.30), rounded to four decimal
    places; column E is column B times column D, rounded to cents; line 18 is their total.
    """
    form = _P9_FORM
    _need_reviewed(form, reviewed)
    if not isinstance(rows, (list, tuple)) or not rows:
        raise refuse(form, "18", "Worksheet B needs at least one base erosion payment row.",
                     "Enter the payment rows or enter line 18 directly.")
    out, total = [], ZERO
    with localcontext(arithmetic_context()):
        for index, row in enumerate(rows, 1):
            if not isinstance(row, dict) or set(row) != {"benefit", "treaty_rate_percent"}:
                raise refuse(form, "18", f"Worksheet B row {index} needs benefit and treaty_rate_percent.",
                             "Supply exactly the benefit amount and the treaty rate percent.")
            benefit = _money(row["benefit"], f"Worksheet B row {index} benefit", form=form)
            rate = _dec(row["treaty_rate_percent"], f"Worksheet B row {index} treaty rate percent",
                        form=form, places=6, line="18")
            if rate > 30:
                raise refuse(form, "18", f"Worksheet B row {index} treaty rate percent is above 30.",
                             "Enter the reduced treaty rate as a percent (0 through 30).")
            column_d = (rate / Decimal("30")).quantize(_FOUR, rounding=ROUND_HALF_UP)
            column_e = (benefit * column_d).quantize(CENT, rounding=ROUND_HALF_UP)
            total += column_e
            out.append({"benefit": benefit, "treaty_rate_percent": rate,
                        "column_d": column_d, "column_e": column_e})
    return {"rows": out, "total": total, "source": P9_SOURCE}


def part9_beat(*, section1, section2, reviewed):
    """Schedule K-2 Part IX (BEAT) Section 1 lines 1-5 and Section 2 line 19 column (c).

    section1: {"1".."4": {"a": amount, "b": amount}, "5": {"a": amount}}. Columns (c) for
    lines 1-4 are computed as (a) minus (b).
    section2: {"7".."16": {"a": amount, "b": amount, "c": amount}, "17": {"c": amount},
    "18": {"c": amount}}; lines 17 and 18 may also carry (a) and (b) as zero entries.
    Reserved lines 6, 20, 21 and 22 must be zero when provided.
    """
    form = _P9_FORM
    _need_reviewed(form, reviewed)
    if not isinstance(section1, dict) or not isinstance(section2, dict):
        raise refuse(form, "1", "Part IX needs section1 and section2 mappings.",
                     "Enter both Section 1 and Section 2 amounts.")
    unknown = set(section1) - {"1", "2", "3", "4", "5"}
    if unknown:
        raise refuse(form, "1", f"Unknown Part IX Section 1 line(s): {', '.join(sorted(unknown))}.",
                     "Use lines 1 through 5.")
    if not section1:
        raise refuse(form, "1", "Part IX Section 1 needs at least line 1.",
                     "Enter the gross receipts lines.")
    rows1 = {}
    for key in ("1", "2", "3", "4", "5"):
        if key not in section1:
            continue
        value = section1[key]
        columns = {"a"} if key == "5" else {"a", "b"}
        if not isinstance(value, dict) or set(value) != columns:
            raise refuse(form, key, f"Section 1 line {key} needs columns " + ", ".join(sorted(columns)) + ".",
                         "Supply every column for the line.")
        a = _money(value["a"], f"Section 1 line {key} column (a)", form=form, line=key)
        if key == "5":
            rows1[key] = {"a": a}
            continue
        b = _money(value["b"], f"Section 1 line {key} column (b)", form=form, line=key)
        if b > a:
            raise refuse(form, key, f"Section 1 line {key} column (b) ECI gross receipts exceed column (a).",
                         "Check the gross receipts; non-ECI receipts cannot be negative.")
        rows1[key] = {"a": a, "b": b, "c": a - b}
    if "1" not in rows1:
        raise refuse(form, "1", "Part IX Section 1 line 1 is required.",
                     "Enter gross receipts for section 59A(e).")
    rows2 = {}
    required = set(P9_LINES) | {"17", "18"}
    unknown = set(section2) - required - set(P9_RESERVED)
    if unknown:
        raise refuse(form, "7", f"Unknown Part IX Section 2 line(s): {', '.join(sorted(unknown))}.",
                     "Use lines 7 through 18 and the reserved lines 6, 20, 21 and 22.")
    for line in P9_RESERVED:
        if line in section2:
            value = section2[line]
            if isinstance(value, dict):
                for column, amount in value.items():
                    if column not in ("a", "b", "c") or _money(amount, f"reserved line {line} ({column})",
                                                               form=form, line=line) != ZERO:
                        raise refuse(form, line, f"Section 2 line {line} is reserved for future use; enter 0.",
                                     "Enter zero or leave the reserved line out.")
            elif _money(value, f"reserved line {line}", form=form, line=line) != ZERO:
                raise refuse(form, line, f"Section 2 line {line} is reserved for future use; enter 0.",
                             "Enter zero or leave the reserved line out.")
    for line in P9_LINES:
        if line not in section2:
            raise refuse(form, line, f"Part IX Section 2 needs line {line}.",
                         "Enter every line from 7 through 16 (enter 0 when none).")
        value = section2[line]
        if not isinstance(value, dict) or set(value) != {"a", "b", "c"}:
            raise refuse(form, line, f"Section 2 line {line} needs columns (a), (b) and (c).",
                         "Supply all three columns for the line.")
        rows2[line] = {c: _money(value[c], f"Section 2 line {line} column ({c})", form=form, line=line)
                       for c in ("a", "b", "c")}
    for line in ("17", "18"):
        if line not in section2:
            raise refuse(form, line, f"Part IX Section 2 needs line {line} column (c).",
                         "Enter line 17 and line 18 (enter 0 when none).")
        value = section2[line]
        if not isinstance(value, dict) or "c" not in value or set(value) - {"a", "b", "c"}:
            raise refuse(form, line, f"Section 2 line {line} needs column (c).",
                         "Enter column (c) amount (zero when none).")
        row = {c: _money(value.get(c, "0"), f"Section 2 line {line} column ({c})", form=form, line=line)
               for c in ("a", "b", "c")}
        rows2[line] = row
    total_c = sum((rows2[line]["c"] for line in P9_LINES), ZERO)
    line19 = total_c - (rows2["17"]["c"] + rows2["18"]["c"])
    if line19 < ZERO:
        raise refuse(form, "19", "Section 2 line 19 is below zero; lines 17 and 18 exceed lines 7 through 16.",
                     "Check the base erosion tax benefits on lines 7 through 18.")
    review = ["Section 1 lines 1-4 column (c) = column (a) minus column (b) (i1065s23 page 36).",
              "Section 2 line 19, column (c) = sum of lines 7 through 16, column (c), minus lines 17 "
              "and 18, column (c) (printed form page 16); the line 18 treaty-rate computation is in "
              "part9_line18_worksheet_b (Worksheet B, i1065s23 page 38)."]
    return {"section1": {"lines": rows1}, "section2": {"lines": rows2, "sum_7_to_16_c": total_c,
            "line19": {"c": line19}}, "review": review, "source": P9_SOURCE}


# ---------------------------------------------------------------------------
# Part X (foreign partner)
# ---------------------------------------------------------------------------

_P10_FORM = "Schedule K-2 (Form 1065) Part X"
P10_COLUMNS = ("a", "b", "c", "d", "e", "f", "g")


def _p10_cols(label, table, lines, reserved_lines, *, form):
    out = {c: ZERO for c in P10_COLUMNS}
    for line in lines:
        row = table.get(line)
        if row is None or set(row) != set(P10_COLUMNS):
            raise refuse(form, line, f"Part X {label} line {line}: enter columns (a) through (g).",
                         "Supply every column for the line.")
        for c in P10_COLUMNS:
            value = _money(row[c], f"Part X {label} line {line} column ({c})", form=form, line=line)
            if line in reserved_lines and value != ZERO:
                raise refuse(form, line, f"Part X {label} line {line} is reserved for future use; enter 0.",
                             "Enter zero for a reserved line.")
            out[c] += value
    return out


def part10_foreign_partner(*, gross_income, deductions, section4_reserved=None, reviewed):
    """Schedule K-2/K-3 Part X Section 1 lines 1-20 (line 21), Section 2 lines 1-23 (line 24,
    line 25), and the Section 3 line 1a/1b arithmetic from the printed instructions.

    gross_income: {"1".."20": {column: amount}}; deductions: {"1".."23": {column: amount}};
    columns (a)-(g). Section 4 reserved lines 1-10 (if supplied) must all be zero.
    Section 3 lines 2-8 are reviewed entries not computed here.
    """
    form = _P10_FORM
    _need_reviewed(form, reviewed)
    if not isinstance(gross_income, dict) or not isinstance(deductions, dict):
        raise refuse(form, "1", "Part X needs gross_income and deductions mappings.",
                     "Enter Section 1 gross income and Section 2 deductions.")
    line21 = _p10_cols("Section 1", gross_income, [str(i) for i in range(1, 21)],
                       {"17", "18"}, form=form)
    line24 = _p10_cols("Section 2", deductions, [str(i) for i in range(1, 24)],
                       {"19", "20", "21", "22", "23"}, form=form)
    line25 = {c: line21[c] - line24[c] for c in P10_COLUMNS}
    if section4_reserved is not None:
        if not isinstance(section4_reserved, dict):
            raise refuse(form, "4", "Part X Section 4 reserved lines must be a mapping of line numbers.",
                         "Give reserved lines 1 through 10 as zero.")
        for line, value in section4_reserved.items():
            if str(line) not in {str(i) for i in range(1, 11)}:
                raise refuse(form, "4", f"Part X Section 4 reserved line {line} is not a printed line.",
                             "Use reserved lines 1 through 10.")
            if _money(value, f"Section 4 reserved line {line}", form=form, line="4") != ZERO:
                raise refuse(form, "4", f"Part X Section 4 line {line} is reserved for future use; enter 0.",
                             "Enter zero for a reserved line.")
    section3_start = {"1a": line21["c"] + line21["d"], "1b": line21["a"]}
    section1 = {str(i): {c: _money(gross_income[str(i)][c], f"Part X Section 1 line {i} column ({c})", form=form)
                         for c in P10_COLUMNS} for i in range(1, 21)}
    section2 = {str(i): {c: _money(deductions[str(i)][c], f"Part X Section 2 line {i} column ({c})", form=form)
                         for c in P10_COLUMNS} for i in range(1, 24)}
    review = ["Part X Section 1 line 21 = sum of lines 1 through 20; Section 2 line 24 = sum of lines "
              "1 through 23; line 25 = line 21 minus line 24, per column (printed form pages 16-18).",
              "Section 3 line 1a = Section 1 line 21 columns (c) plus (d); line 1b = column (a) "
              "(i1065s23 page 42). Section 3 lines 2-8 remain reviewed entries."]
    return {"21": line21, "24": line24, "25": line25, "section3_start": section3_start,
            "section1": section1, "section2": section2,
            "review": review, "source": P10_SOURCE}


# ---------------------------------------------------------------------------
# Part XI (section 871(m) covered partnerships) and Part XII (QDD tax liability)
# ---------------------------------------------------------------------------

_P11_FORM = "Schedule K-2/K-3 (Form 1065) Part XI"
_P12_FORM = "Schedule K-2/K-3 (Form 1065) Part XII"


def _four_up(value, label, *, form, line):
    d = _dec(value, label, form=form, places=12, line=line)
    return d.quantize(_FOUR, rounding=ROUND_CEILING)


def part11_871m(*, periods, reviewed, covered=None, units=None):
    """Part XI line 3 allocation periods: column (e) = (c) dividends + (d) dividend equivalents.

    Amounts in (c), (d) and (e) are reported to four decimal places, rounding up any excess
    (i1065s23 page 43). ``periods`` is a list of 1 to 4 mappings with ``begin``, ``end``,
    ``dividends`` and ``dividend_equivalents`` (dates are kept as entered text).
    ``covered`` is the line 1 check box answer and ``units`` is line 2 (20 for K-2 total units,
    or K-3 units held by the partner), both optional reviewed entries.
    """
    form = _P11_FORM
    _need_reviewed(form, reviewed)
    if not isinstance(periods, (list, tuple)) or not periods or len(periods) > 4:
        raise refuse(form, "3", "Part XI line 3 takes 1 to 4 allocation periods.",
                     "Enter the allocation period rows.")
    if covered is not None and type(covered) is not bool:
        raise refuse(form, "1", "Part XI line 1 covered answer must be true or false.",
                     "Set covered to true or false.")
    units_value = None
    if units is not None:
        units_value = _dec(units, "Part XI line 2 units", form=form, places=0, line="2")
    out = []
    for index, period in enumerate(periods, 1):
        if not isinstance(period, dict):
            raise refuse(form, "3", f"Part XI allocation period {index} must be a mapping.",
                         "Give each allocation period as a mapping.")
        unknown = set(period) - {"begin", "end", "dividends", "dividend_equivalents"}
        if unknown:
            raise refuse(form, "3", f"Part XI allocation period {index} has unknown key(s): "
                         f"{', '.join(sorted(unknown))}.", "Remove unknown keys.")
        if "dividends" not in period or "dividend_equivalents" not in period:
            raise refuse(form, "3", f"Part XI allocation period {index} needs dividends and "
                         "dividend_equivalents.", "Enter columns (c) and (d).")
        dividends = _four_up(period["dividends"], f"Part XI period {index} column (c) dividends",
                             form=form, line="3")
        equivalents = _four_up(period["dividend_equivalents"],
                               f"Part XI period {index} column (d) dividend equivalents",
                               form=form, line="3")
        out.append({"begin": period.get("begin"), "end": period.get("end"),
                    "dividends": dividends, "dividend_equivalents": equivalents,
                    "total": dividends + equivalents})
    review = ["Part XI line 3(c), (d) and (e) are reported to four decimal places, rounding up any "
              "excess amount (i1065s23 page 43); line 3(e) total = (c) + (d)."]
    return {"covered": covered, "units": units_value, "line3": out,
            "review": review, "source": P11_SOURCE}


def part12_qdd(*, lines, reviewed, qdd=None):
    """Part XII QDD tax liability summary: column (c) = (a) x (b) per line; line 6 total.

    lines maps printed lines ("1", "2", "3", "4" and income-type lines "5a"-"5g") to
    {"gross": amount, "rate": decimal rate from 0 to 1}. For calendar year 2025 lines 1 and 3
    are not required and line 2 only needs columns (a) and (b) (i1065s23 page 43); omitted
    lines return no entry. Line 6 = sum of column (c) for lines 5a-5g.
    """
    form = _P12_FORM
    _need_reviewed(form, reviewed)
    if not isinstance(lines, dict) or not lines:
        raise refuse(form, "1", "Part XII needs at least one QDD summary line.",
                     "Enter the line amounts and withholding rates.")
    allowed = ("1", "2", "3", "4", "5a", "5b", "5c", "5d", "5e", "5f", "5g")
    unknown = set(lines) - set(allowed)
    if unknown:
        raise refuse(form, "5", f"Unknown Part XII line(s): {', '.join(sorted(unknown))}.",
                     "Use lines 1 through 4 and the line 5 income-type rows 5a-5g.")
    out = {}
    with localcontext(arithmetic_context()):
        for key in allowed:
            if key not in lines:
                continue
            value = lines[key]
            if not isinstance(value, dict) or set(value) != {"gross", "rate"}:
                raise refuse(form, key, f"Part XII line {key} needs gross and rate.",
                             "Supply column (a) gross amount and column (b) withholding rate.")
            gross = _money(value["gross"], f"Part XII line {key} column (a) gross amount",
                           form=form, line=key)
            rate = _dec(value["rate"], f"Part XII line {key} column (b) withholding rate",
                        form=form, places=12, line=key)
            if rate > 1:
                raise refuse(form, key, f"Part XII line {key} withholding rate must be from 0 to 1.",
                             "Enter the rate as a decimal from 0 to 1.")
            out[key] = {"gross": gross, "rate": rate,
                        "tax": (gross * rate).quantize(CENT, rounding=ROUND_HALF_UP)}
    line6 = sum((out[k]["tax"] for k in allowed if k.startswith("5") and k in out), ZERO)
    review = ["Part XII column (c) = column (a) multiplied by column (b) (i1065s23 page 43); "
              "line 6 = total of the line 5 amounts (income-type rows 5a-5g).",
              "For calendar year 2025 lines 1 and 3 are not required; line 2 requires columns (a) "
              "and (b) (i1065s23 page 43)."]
    return {"qdd": qdd, "lines": out, "6": line6, "review": review, "source": P12_SOURCE}
