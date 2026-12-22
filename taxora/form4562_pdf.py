"""Fill the pinned 2025 Form 4562 official PDF (Part VI amortization and Part V Section C).

Every key comes from the visually checked 2025 field map
(data/pdf_field_maps/4562-2025.json) and is filled through ``taxora.pdf_fill.fill_form``:

- Part VI line 42 (page 3): the form prints two rows of columns (a)-(f)
  (keys ``p3:w1..w6`` and ``p3:w7..w12``).  More than two line 42 rows are refused
  because no statement page is built.
- Part VI line 43 (page 3): the form prints one amount box in column (f) (key
  ``p3:43``) and no description rows; the box receives the total of the line 43
  column (f) amounts.
- Part VI line 44 (page 3, key ``p3:44``): the total of the line 42 and line 43
  column (f) amounts, checked against ``part_vi()["line44"]``.
- Part V Section C lines 37-41 (page 3): one check box pair per question, Yes on
  the left (``p3:cb1``, ``cb3``, ``cb5``, ``cb7``, ``cb9``) and No on the right
  (``p3:cb2``, ``cb4``, ``cb6``, ``cb8``, ``cb10``), verified against the printed
  form: the Yes column sits at x=524.8 and the No column at x=555.5, and the
  boxes at x=526.8 and x=555.6 belong to the left and right box of each pair.

Amounts come from ``taxora.form4562_amortization`` results (``part_vi()`` and
``section_c()``).  A caller may add other reviewed values for any mapped 2025 key
through ``extra`` as ``{(page, key): text}``; unmapped keys and duplicate keys are
refused.  2024 has no Part VI/Section C field map, so this module handles 2025 only.
"""
from decimal import Decimal, InvalidOperation
from pathlib import Path

from taxora.field_map_generated import mapped_lines
from taxora.individual_payroll import WorkpaperError, guided
from taxora.money import amount

YEAR = 2025
FORM = "4562"
TEMPLATE_NAME = "f4562--2025.pdf"
PART_VI_COLUMNS = ("a", "b", "c", "d", "e", "f")
# p3:w1..w6 = line 42 printed row 1 columns (a)-(f); p3:w7..w12 = printed row 2.
PART_VI_ROWS = ((1, 2, 3, 4, 5, 6), (7, 8, 9, 10, 11, 12))
LINE43_KEY = "43"
LINE44_KEY = "44"
# Section C lines 37-41: (Yes key, No key) on page 3.
SECTION_C_KEYS = {
    "37": ("cb1", "cb2"),
    "38": ("cb3", "cb4"),
    "39": ("cb5", "cb6"),
    "40": ("cb7", "cb8"),
    "41": ("cb9", "cb10"),
}


def _amount_text(value, label):
    if value is None or isinstance(value, bool):
        raise guided("Form 4562", label,
            f"Form 4562 {label} must be a money amount.",
            "Enter " + label + " as a money amount.")
    try:
        return amount(Decimal(str(value)))
    except (InvalidOperation, ValueError, ArithmeticError, TypeError):
        raise guided("Form 4562", label,
            f"Form 4562 {label} must be a money amount.",
            "Enter " + label + " as a money amount.") from None


def _cell_text(value, label):
    if not isinstance(value, str) or not value.strip():
        raise guided("Form 4562", label,
            f"Form 4562 {label} must be one line of text.",
            "Enter " + label + " as one line of text.")
    return value.strip()


def _row(row, label):
    if type(row) is not dict or set(row) != set(PART_VI_COLUMNS):
        raise guided("Form 4562", label,
            f"Form 4562 {label} needs columns a, b, c, d, e and f; give a part_vi() result.",
            "Pass a row from a part_vi() result.")
    return {
        "a": _cell_text(row["a"], f"{label} column (a)"),
        "b": _cell_text(row["b"], f"{label} column (b)"),
        "c": _amount_text(row["c"], f"{label} column (c)"),
        "d": _cell_text(row["d"], f"{label} column (d)"),
        "e": _cell_text(row["e"], f"{label} column (e)"),
        "f": _amount_text(row["f"], f"{label} column (f)"),
    }


def part_vi_values(part_vi):
    """Return {(3, key): text} for Part VI lines 42-44 from ``part_vi()``.

    ``part_vi`` is the result of ``taxora.form4562_amortization.part_vi``:
    ``line42`` rows (at most two fit the printed rows), ``line43`` rows (their
    column (f) amounts add to the single printed line 43 box) and ``line44``.
    An empty result returns {} so an unused Part VI stays blank.
    """
    if type(part_vi) is not dict or any(k not in part_vi for k in ("line42", "line43", "line44")):
        raise guided("Form 4562", "Part VI",
            "Form 4562 Part VI needs a part_vi() result with line42, line43 and line44.",
            "Pass the part_vi() result.")
    rows42_raw, rows43_raw = part_vi["line42"], part_vi["line43"]
    if type(rows42_raw) is not list or type(rows43_raw) is not list:
        raise guided("Form 4562", "Part VI lines 42 and 43",
            "Form 4562 Part VI line42 and line43 must be lists of rows.",
            "Supply lines 42 and 43 as lists of rows.")
    if len(rows42_raw) > len(PART_VI_ROWS):
        raise guided("Form 4562", "Part VI line 42",
            f"Form 4562 Part VI line 42 has {len(rows42_raw)} rows; the form prints two rows and no "
            "statement page is built. Use two or fewer rows.",
            "Use two or fewer line 42 rows; prepare a statement outside the package.")
    rows42 = [_row(r, f"Part VI line 42 row {i}") for i, r in enumerate(rows42_raw, 1)]
    rows43 = [_row(r, f"Part VI line 43 row {i}") for i, r in enumerate(rows43_raw, 1)]
    total42 = sum((Decimal(r["f"]) for r in rows42), Decimal("0.00"))
    total43 = sum((Decimal(r["f"]) for r in rows43), Decimal("0.00"))
    line44 = _amount_text(part_vi["line44"], "line 44")
    if Decimal(line44) != total42 + total43:
        raise guided("Form 4562", "Line 44",
            f"Form 4562 line 44 ({line44}) does not equal the column (f) totals of lines 42 and 43 "
            f"({amount(total42 + total43)}).",
            "Recalculate with part_vi() so line 44 equals the column (f) totals.")
    out = {}
    for index, row in enumerate(rows42):
        for column, number in zip(PART_VI_COLUMNS, PART_VI_ROWS[index]):
            out[(3, f"w{number}")] = row[column]
    if rows43:
        out[(3, LINE43_KEY)] = amount(total43)
    if rows42 or rows43:
        out[(3, LINE44_KEY)] = line44
    return out


def section_c_values(section_c):
    """Return {(3, key): "X"} for Part V Section C lines 37-41 from ``section_c()``.

    ``section_c`` is the result of ``taxora.form4562_amortization.section_c``:
    ``exceptions`` lists the lines answered Yes.  Every question gets one mark:
    Yes if it is in ``exceptions``, otherwise No.
    """
    if type(section_c) is not dict or "exceptions" not in section_c:
        raise guided("Form 4562", "Section C",
            "Form 4562 Section C needs a section_c() result with an exceptions list.",
            "Pass the section_c() result.")
    exceptions = section_c["exceptions"]
    if type(exceptions) is not list or len(set(map(str, exceptions))) != len(exceptions):
        raise guided("Form 4562", "Section C",
            "Form 4562 Section C exceptions must be a list of line numbers.",
            "Supply exceptions as a list of line numbers.")
    cleaned = [str(q) for q in exceptions]
    if any(q not in SECTION_C_KEYS for q in cleaned):
        raise guided("Form 4562", "Section C",
            "Form 4562 Section C exceptions must name lines 37, 38, 39, 40 or 41.",
            "List only lines 37, 38, 39, 40 or 41.")
    out = {}
    for question, (yes_key, no_key) in SECTION_C_KEYS.items():
        out[(3, yes_key if question in cleaned else no_key)] = "X"
    return out


def form_values(*, part_vi=None, section_c=None, extra=None):
    """Return {(page, key): text} for Form 4562 from Part VI and Section C results.

    ``part_vi`` and ``section_c`` are the results of the matching
    ``taxora.form4562_amortization`` functions.  ``extra`` (optional) maps
    reviewed ``(page, key)`` pairs to text for other mapped 2025 keys.  Every key
    must be in the 2025 field map, and no key may be given twice.
    """
    out = {}
    if part_vi is not None:
        out.update(part_vi_values(part_vi))
    if section_c is not None:
        for key, value in section_c_values(section_c).items():
            if key in out:
                raise guided("Form 4562", f"Line {key[1]}",
                    f"Form 4562 line {key[1]} on page {key[0]} was given twice.",
                    "Give each page and line only once.")
            out[key] = value
    if extra is not None:
        if type(extra) is not dict:
            raise guided("Form 4562", "Extra values",
                "Form 4562 extra values must be a mapping of (page, key) pairs to text.",
                "Supply extra values as a mapping of (page, key) pairs to text.")
        present = set(mapped_lines(FORM, YEAR))
        for key, value in extra.items():
            if (not isinstance(key, tuple) or len(key) != 2 or type(key[0]) is not int
                    or type(key[1]) is not str or not key[1].strip()):
                raise guided("Form 4562", "Extra values",
                    "Form 4562 extra values use (page, key) pairs from the 2025 field map.",
                    "Use (page, key) pairs from the 2025 field map.")
            page, line = key
            if f"p{page}:{line}" not in present:
                raise guided("Form 4562", f"Line {line!r}",
                    f"Form 4562 line {line!r} on page {page} has no verified field in the 2025 map.",
                    "Use a line that has a verified field in the 2025 map.")
            if key in out:
                raise guided("Form 4562", f"Line {line!r}",
                    f"Form 4562 line {line!r} on page {page} was given twice.",
                    "Give each page and line only once.")
            if type(value) is not str:
                raise guided("Form 4562", f"Line {line!r}",
                    f"Form 4562 line {line!r} on page {page} must be text.",
                    "Pass the value as text.")
            out[key] = value
    return out


def default_template_dir(root=None):
    """Return the first pinned template folder that holds f4562--2025.pdf."""
    base = Path(root) if root is not None else Path(__file__).resolve().parent.parent
    for folder in (base / "data" / "form_library", base / "references" / "federal" / "irs" / str(YEAR)):
        if (folder / TEMPLATE_NAME).is_file():
            return folder
    return None


def build_4562_pdf(values, template_dir, *, copy="client"):
    """Return the filled Form 4562 PDF bytes for reviewed 2025 values."""
    from taxora.pdf_fill import fill_form
    from taxora.print_set import COPIES, PrintSetError

    if copy not in COPIES:
        raise PrintSetError(f"Copy must be one of {COPIES}.")
    if type(values) is not dict or not values:
        raise PrintSetError("Form 4562 has no values to print.")
    template = Path(template_dir) / TEMPLATE_NAME
    if not template.is_file():
        raise PrintSetError(f"The official Form 4562 template {TEMPLATE_NAME} is not in {Path(template_dir).name}.")
    try:
        return fill_form(FORM, YEAR, template, values)
    except WorkpaperError as exc:
        raise PrintSetError(f"4562: {exc}") from None
