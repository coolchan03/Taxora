"""Official-form printing for Schedule R (Form 990), Parts I-VI, from reviewed workpapers.

The current official Schedule R (Form 990) is a fillable AcroForm PDF (Rev. December 2024,
5 pages, 585 widgets; pinned in data/irs-990-schedules-pdf-sha256.json as f990sr.pdf with
SHA-256 ec53b688cf1902345c8bb284555a795598b8348b0e40f0de2d4ac4d7c03ebff4). The review copy
in taxora/review_copy_pdf.py is therefore not needed for this schedule; the other two
XFA-only forms (8985 and 8986) still use review copies.

`schedule_r_pdf(result, template_dir, name=..., ein=...)` fills the pinned official PDF
from the result dictionaries produced by taxora/form990_schedule_r.py (part1 through
part6) and an optional Part VII text. It prints only values that are present. The field
map data/pdf_field_maps/990sr-2025.json maps every widget once (scripts/build_990sr_map.py).

Result shape:
  {"name": str, "ein": str,
   "part1": part1(...) rows, "part2": part2(...) rows,
   "part3": part3(...) rows, "part4": part4(...) rows,
   "part5": part5(...) -> {"1": {a..s: bool}, "2": rows},
   "part6": part6(...) -> {"rows": rows, ...} (a plain list is also accepted),
   "part7": optional supplemental information text or lines}

Only the printed rows are filled: 6 rows for Part I, 7 each for Parts II-IV, 6 rows for
Part V line 2, and 16 rows for Part VI. More rows are refused instead of being dropped.
Each row dictionary uses the keys returned by form990_schedule_r.py; the two-line column
(a) accepts the row's "a" on the first line and an optional "a2" (or "address_ein") on the
second line. Part VI's not_over_5_percent and investment_exclusion lists are engine notes,
not printed fields, and are ignored here.

Output is a filled copy of the official form for review, not a filing and not e-filing.
"""
from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path

from .individual_payroll import guided
from .pdf_fill import fill_form

FORM = "Schedule R (Form 990)"
KEY = "990sr"
YEAR = 2025
TEMPLATE_NAME = "f990sr.pdf"
LETTERS = tuple("abcdefghijklmnopqrs")
MAX_ROWS = {"part1": 6, "part2": 7, "part3": 7, "part4": 7, "part6": 16, "V.2": 6}


def _refuse(where, reason, fix):
    raise guided(FORM, where, reason, fix)


def _text(value, where, *, multiline=False):
    if value is None:
        return None
    if isinstance(value, bool):
        _refuse(where, f"{where} must be text, not true/false.",
                f"Enter text for {where}, or leave it blank.")
    text = str(value)
    if multiline:
        text = text.replace("\r\n", "\n").replace("\r", "\n").strip("\n")
        if not text.strip():
            return None
        if len(text) > 4000:
            _refuse(where, f"{where} is longer than 4,000 characters.",
                    "Shorten the supplemental text before printing.")
        return text
    text = " ".join(text.split())
    if not text:
        return None
    if len(text) > 120:
        _refuse(where, f"{where} is longer than 120 characters for a printed line.",
                "Shorten the value; use Part VII for longer explanations.")
    return text


def _money(value, where):
    if value is None:
        return None
    if isinstance(value, bool):
        _refuse(where, f"{where} must be an amount, not true/false.",
                "Enter the dollar amount as a number or exact decimal text.")
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value).replace(",", "").strip())
    except (InvalidOperation, ValueError):
        _refuse(where, f"{where}: {value!r} is not an amount.",
                "Enter the dollar amount with at most two decimal places.")
    if not amount.is_finite():
        _refuse(where, f"{where}: {value!r} is not an amount.",
                "Enter the dollar amount with at most two decimal places.")
    if amount.as_tuple().exponent < -2:
        _refuse(where, f"{where}: {value!r} has more than two decimals.",
                "Round the amount to cents before printing.")
    return f"{amount:.2f}"


def _put(values, page, key, value, where, *, money=False, multiline=False):
    text = _money(value, where) if money else _text(value, where, multiline=multiline)
    if text is not None:
        values[(page, key)] = text


def _choice(values, page, stem, value, where):
    if value is None:
        return
    if type(value) is not bool:
        _refuse(where, f"{where} must be true or false.",
                f"Set {where} to true (Yes) or false (No), or leave it blank.")
    values[(page, f"{stem}.{'yes' if value else 'no'}")] = "X"


def _rows(result, key, label, limit):
    rows = result.get(key)
    if rows is None:
        return []
    if key == "part6" and isinstance(rows, dict):
        rows = rows.get("rows") or []
    if not isinstance(rows, (list, tuple)):
        _refuse(label, f"{label} must be a list of rows.",
                f"Give {label} as the list returned by form990_schedule_r.py, or leave it out.")
    rows = list(rows)
    if len(rows) > limit:
        _refuse(label, f"Schedule R has {limit} printed {label} rows; {len(rows)} were given.",
                f"Use only {limit} rows; put extra detail on Part VII or remove the extra rows.")
    for n, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            _refuse(f"{label} row {n}", f"{label} row {n} must be a mapping of columns.",
                    "Give each row as the dictionary returned by form990_schedule_r.py.")
    return rows


def schedule_r_values(result, *, name=None, ein=None):
    """({(page, key): text},) for the pinned Schedule R (Form 990) field map.

    Returns the values accepted by taxora.pdf_fill.fill_form for form "990sr", year 2025.
    Check boxes are returned as "X"; unselected boxes are left out.
    """
    if not isinstance(result, dict):
        _refuse("Calculate", "Schedule R inputs must be a mapping.",
                "Give the result dictionary with part1 through part6.")
    org = result.get("name") if name is None else name
    org_ein = result.get("ein") if ein is None else ein
    if not isinstance(org, str) or not org.strip():
        _refuse("Name of organization", "The organization name is blank.",
                "Enter the name shown on Form 990 before printing Schedule R.")
    if not isinstance(org_ein, str) or not org_ein.strip():
        _refuse("Employer identification number", "The employer identification number is blank.",
                "Enter the EIN shown on Form 990 before printing Schedule R.")

    out = {}
    _put(out, 1, "name", org, "Name of organization")
    _put(out, 1, "ein", org_ein, "Employer identification number")

    # Part I.
    rows = _rows(result, "part1", "Part I", MAX_ROWS["part1"])
    for n, row in enumerate(rows, 1):
        where = f"Part I row {n}"
        _put(out, 1, f"I.{n}.a1", row.get("a"), f"{where} column (a) first line")
        _put(out, 1, f"I.{n}.a2", row.get("a2", row.get("address_ein")), f"{where} column (a) second line")
        for column, key in (("b", "b"), ("c", "c")):
            _put(out, 1, f"I.{n}.{column}", row.get(key), f"{where} column ({column})")
        _put(out, 1, f"I.{n}.d", row.get("d"), f"{where} column (d) total income", money=True)
        _put(out, 1, f"I.{n}.e", row.get("e"), f"{where} column (e) end-of-year assets", money=True)
        _put(out, 1, f"I.{n}.f", row.get("f"), f"{where} column (f)")

    # Part II.
    rows = _rows(result, "part2", "Part II", MAX_ROWS["part2"])
    for n, row in enumerate(rows, 1):
        where = f"Part II row {n}"
        _put(out, 1, f"II.{n}.a1", row.get("a"), f"{where} column (a) first line")
        _put(out, 1, f"II.{n}.a2", row.get("a2", row.get("address_ein")), f"{where} column (a) second line")
        for column in ("b", "c", "d", "e", "f"):
            _put(out, 1, f"II.{n}.{column}", row.get(column), f"{where} column ({column})")
        _choice(out, 1, f"II.{n}.g", row.get("g"), f"{where} column (g) controlled entity")

    # Part III.
    rows = _rows(result, "part3", "Part III", MAX_ROWS["part3"])
    for n, row in enumerate(rows, 1):
        where = f"Part III row {n}"
        _put(out, 2, f"III.{n}.a1", row.get("a"), f"{where} column (a) first line")
        _put(out, 2, f"III.{n}.a2", row.get("a2", row.get("address_ein")), f"{where} column (a) second line")
        for column in ("b", "c", "d", "e"):
            _put(out, 2, f"III.{n}.{column}", row.get(column), f"{where} column ({column})")
        _put(out, 2, f"III.{n}.f", row.get("f"), f"{where} column (f) share of total income", money=True)
        _put(out, 2, f"III.{n}.g", row.get("g"), f"{where} column (g) share of end-of-year assets", money=True)
        _choice(out, 2, f"III.{n}.h", row.get("h"), f"{where} column (h) disproportionate allocations")
        _put(out, 2, f"III.{n}.i", row.get("i"), f"{where} column (i) Code V amount")
        _choice(out, 2, f"III.{n}.j", row.get("j"), f"{where} column (j) general or managing partner")
        _put(out, 2, f"III.{n}.k", row.get("k"), f"{where} column (k) percentage ownership")

    # Part IV.
    rows = _rows(result, "part4", "Part IV", MAX_ROWS["part4"])
    for n, row in enumerate(rows, 1):
        where = f"Part IV row {n}"
        _put(out, 2, f"IV.{n}.a1", row.get("a"), f"{where} column (a) first line")
        _put(out, 2, f"IV.{n}.a2", row.get("a2", row.get("address_ein")), f"{where} column (a) second line")
        for column in ("b", "c", "d", "e"):
            _put(out, 2, f"IV.{n}.{column}", row.get(column), f"{where} column ({column})")
        _put(out, 2, f"IV.{n}.f", row.get("f"), f"{where} column (f) share of total income", money=True)
        _put(out, 2, f"IV.{n}.g", row.get("g"), f"{where} column (g) share of end-of-year assets", money=True)
        _put(out, 2, f"IV.{n}.h", row.get("h"), f"{where} column (h) percentage ownership")
        _choice(out, 2, f"IV.{n}.i", row.get("i"), f"{where} column (i) controlled entity")

    # Part V.
    part5 = result.get("part5")
    if part5 is None:
        part5 = {}
    if not isinstance(part5, dict):
        _refuse("Part V", "Part V must be the mapping {'1': ..., '2': ...} returned by part5().",
                "Give part5 as {'1': line 1 answers, '2': line 2 rows}, or leave it out.")
    line1 = part5.get("1")
    if line1 is not None:
        if not isinstance(line1, dict):
            _refuse("Part V line 1", "Part V line 1 must map letters a through s to true or false.",
                    "Give {'a': true/false, ...} for the letters answered on line 1.")
        unknown = sorted(set(line1) - set(LETTERS))
        if unknown:
            _refuse("Part V line 1", f"Unknown Part V line 1 letter(s): {', '.join(unknown)}.",
                    "Use only letters a through s.")
        for letter in LETTERS:
            if letter in line1:
                _choice(out, 3, f"V.1.{letter}", line1[letter], f"Part V line 1{letter}")
    line2 = part5.get("2")
    if line2 is None:
        line2 = []
    if not isinstance(line2, (list, tuple)):
        _refuse("Part V line 2", "Part V line 2 must be a list of transaction rows.",
                "Give the rows returned by part5()['2'], or leave it out.")
    if len(line2) > MAX_ROWS["V.2"]:
        _refuse("Part V line 2", f"Schedule R has 6 printed Part V line 2 rows; {len(line2)} were given.",
                "Use only 6 rows; put extra detail on Part VII or remove the extra rows.")
    for n, row in enumerate(line2, 1):
        if not isinstance(row, dict):
            _refuse(f"Part V line 2 row {n}", f"Part V line 2 row {n} must be a mapping.",
                    "Give each row as the dictionary returned by part5().")
        where = f"Part V line 2 row {n}"
        _put(out, 3, f"V.2.{n}.a", row.get("a"), f"{where} column (a)")
        _put(out, 3, f"V.2.{n}.b", row.get("b"), f"{where} column (b)")
        _put(out, 3, f"V.2.{n}.c", row.get("c"), f"{where} column (c) amount", money=True)
        _put(out, 3, f"V.2.{n}.d", row.get("d"), f"{where} column (d)")

    # Part VI.
    rows = _rows(result, "part6", "Part VI", MAX_ROWS["part6"])
    for n, row in enumerate(rows, 1):
        where = f"Part VI row {n}"
        _put(out, 4, f"VI.{n}.a1", row.get("a"), f"{where} column (a) first line")
        _put(out, 4, f"VI.{n}.a2", row.get("a2", row.get("address_ein")), f"{where} column (a) second line")
        for column in ("b", "c", "d"):
            _put(out, 4, f"VI.{n}.{column}", row.get(column), f"{where} column ({column})")
        _choice(out, 4, f"VI.{n}.e", row.get("e"), f"{where} column (e) all partners 501(c)(3)")
        _put(out, 4, f"VI.{n}.f", row.get("f"), f"{where} column (f) share of total income", money=True)
        _put(out, 4, f"VI.{n}.g", row.get("g"), f"{where} column (g) share of end-of-year assets", money=True)
        _choice(out, 4, f"VI.{n}.h", row.get("h"), f"{where} column (h) disproportionate allocations")
        _put(out, 4, f"VI.{n}.i", row.get("i"), f"{where} column (i) Code V amount")
        _choice(out, 4, f"VI.{n}.j", row.get("j"), f"{where} column (j) general or managing partner")
        _put(out, 4, f"VI.{n}.k", row.get("k"), f"{where} column (k) percentage ownership")

    # Part VII.
    part7 = result.get("part7", result.get("supplemental_information"))
    if isinstance(part7, (list, tuple)):
        part7 = "\n".join(str(line) for line in part7)
    _put(out, 5, "VII.text", part7, "Part VII supplemental information", multiline=True)
    return out


def schedule_r_pdf(result, template_dir, *, name=None, ein=None):
    """Fill the pinned official Schedule R (Form 990) and return the PDF bytes."""
    values = schedule_r_values(result, name=name, ein=ein)
    return fill_form(KEY, YEAR, Path(template_dir) / TEMPLATE_NAME, values)
