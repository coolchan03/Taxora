"""Schedule M-3 (Form 1120-F) 2025 reconciliation arithmetic.

Sources (pinned, data/irs-2025-pdf-sha256.json):
  - f1120fm3--2025.pdf (printed Schedule M-3 (Form 1120-F) 2025, 4 pages)
  - i1120fm3--2025.pdf (Instructions for Schedule M-3 (Form 1120-F), Oct 30, 2025)

Form rules used (printed on the form or stated in the instructions):
  - Part I, line 11: "Combine lines 4 through 10" (line 11 is the sum of the
    signed amounts on lines 4, 5a, 5b, 5c, 5d, 6, 7a, 7b, 8, 9 and 10; the
    instructions' examples enter losses as negative numbers).
  - Part II, line 25: "Total income (loss) items. Combine lines 1 through 24."
  - Part III, line 33: "Total expense/deduction items. Combine lines 1 through
    32."
  - Part II, line 26: the inverse of Part III, line 33 (instructions for Part
    II line 26 and Part III line 33: report the negative of each column).
  - Part II, line 27: other items with no differences. The instructions (i1120fm3,
    "Line 27. Other Items With No Differences") say to report the entire amount
    in columns (a) and (e) of line 27.
  - Part II, line 28: "Reconciliation totals. Combine lines 25 through 27."
  - Printed note under Part II line 28: column (a) must equal Part I line 11,
    and column (e) must equal Form 1120-F, page 5, line 29.

Defaults chosen (not stated as arithmetic on the form, so flagged here):
  - A detail row that is left out counts as zero. A row that is present must
    give all five columns (a) through (e); the instructions say all columns must
    be completed.
  - Computed rows (Part II lines 25, 26 and 28; Part III line 33) are refused
    in the input so entered totals cannot disagree with the arithmetic.
  - Column (e) is taken as entered. The instructions give line-specific column
    (e) reporting (for example Part III lines 26b and 31 report the same amount
    in columns (d) and (e)), so no per-row (e) = (a)+(b)+(c)+(d) identity is
    imposed.
  - Part I alone is accepted (the instructions let smaller or voluntary filers
    complete through Part I and Schedule M-1 instead of Parts II and III). When
    Part II or Part III rows are supplied, both parts are treated as completed
    and the two printed ties are checked.
"""
from decimal import Decimal, localcontext

from taxora.diagnostics import DiagnosticError, make, refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import amount, require_reviewed

FORM = "Schedule M-3 (Form 1120-F)"
TAX_YEAR = 2025
COLUMNS = ("a", "b", "c", "d", "e")
ZERO = Decimal("0.00")

SOURCES = {
    "f1120fm3--2025.pdf": "7271cf195fbc326270ce2bf8795b61bf79118d4aa4f8bab296e85c4687d6ccd2",
    "i1120fm3--2025.pdf": "0b8e61b4ac24858a5ecd94cee70dc942adfb3b4e4a6d1384d99cde250c93a0e6",
}

PART1_LINES = ("4", "5a", "5b", "5c", "5d", "6", "7a", "7b", "8", "9", "10")

# Part II income (loss) rows on printed pages 2-3, before the lines 25-28 totals.
PART2_INCOME_ROWS = (
    "1", "2", "3a", "3b", "3c", "4a", "4b", "4c", "5", "6", "7", "8", "9", "10",
    "11", "12", "13", "14a", "14b", "14c", "14d", "15", "16a", "16b", "16c",
    "17", "18", "19", "20", "21a", "21b", "21c", "21d", "21e", "21f", "21g",
    "22", "23", "24",
)
# Line 27 (other items with no differences) is an input row; lines 25, 26 and
# 28 are computed.
PART2_INPUT_ROWS = PART2_INCOME_ROWS + ("27",)
PART2_COMPUTED = ("25", "26", "28")

# Part III expense/deduction rows on printed pages 3-4, before line 33.
PART3_ROWS = tuple(str(n) for n in range(1, 26)) + ("26a", "26b", "26c", "26d", "26e") \
    + tuple(str(n) for n in range(27, 33))
PART3_COMPUTED = ("33",)


def _row(part, key, value):
    """One printed row as {a,b,c,d,e: Decimal}; every column is required."""
    where = f"Part {part} line {key}"
    if type(value) is not dict:
        raise refuse(FORM, where, f"{where} must be a mapping of columns (a) through (e).",
                     f"Enter {where} as an object with columns a, b, c, d and e.")
    normalized = {str(column).strip().lower(): column for column in value}
    unknown = sorted(set(normalized) - set(COLUMNS))
    if unknown:
        raise refuse(FORM, where, f"{where} has unknown column(s): {', '.join(unknown)}.",
                     "Use only columns a, b, c, d and e.")
    missing = [column for column in COLUMNS if column not in normalized]
    if missing:
        raise refuse(FORM, where,
                     f"{where} is missing column(s): {', '.join(missing)}.",
                     f"Enter every column (a) through (e) for {where}, or leave the row out.")
    out = {}
    for column in COLUMNS:
        label = f"{where} column ({column})"
        out[column] = amount(FORM, label, label, value[normalized[column]], signed=True)
    return out


def _zero_row():
    return {column: ZERO for column in COLUMNS}


def part1_line11(lines=None):
    """Part I line 11: the sum of the signed amounts on lines 4 through 10."""
    lines = dict(lines or {})
    for key in lines:
        if str(key) not in PART1_LINES:
            where = f"Part I line {key}"
            raise refuse(FORM, where,
                         f"{where} is not an entry line in the Part I calculation.",
                         "Use lines 4, 5a, 5b, 5c, 5d, 6, 7a, 7b, 8, 9 and 10; line 11 is computed.")
    parsed = {}
    for key in PART1_LINES:
        if key in lines:
            label = f"Part I line {key}"
            parsed[key] = amount(FORM, label, label, lines[key], signed=True)
        else:
            parsed[key] = ZERO
    with localcontext(arithmetic_context()):
        total = ZERO
        for key in PART1_LINES:
            total += parsed[key]
    return parsed, total


def part2_income_total(rows):
    """Part II line 25: lines 1 through 24 combined, by column."""
    rows = dict(rows or {})
    total = _zero_row()
    parsed = {}
    for raw_key, row in rows.items():
        key = str(raw_key)
        if key in PART2_COMPUTED:
            raise refuse(FORM, f"Part II line {key}",
                         f"Part II line {key} is computed; do not enter it.",
                         "Enter the detail rows 1 through 24 and (if any) line 27; the totals are figured here.")
        if key not in PART2_INPUT_ROWS:
            raise refuse(FORM, f"Part II line {key}",
                         f"Part II line {key} is not a printed detail row on the 2025 form.",
                         "Use the printed Part II rows 1 through 24, or line 27 for other items with no differences.")
        parsed[key] = _row("II", key, row)
    for key in PART2_INCOME_ROWS:
        if key in parsed:
            for column in COLUMNS:
                total[column] += parsed[key][column]
    return parsed, total


def part3_total(rows):
    """Part III line 33: lines 1 through 32 combined, by column."""
    rows = dict(rows or {})
    total = _zero_row()
    parsed = {}
    for raw_key, row in rows.items():
        key = str(raw_key)
        if key in PART3_COMPUTED:
            raise refuse(FORM, f"Part III line {key}",
                         f"Part III line {key} is computed; do not enter it.",
                         "Enter the printed Part III detail rows; line 33 is figured here.")
        if key not in PART3_ROWS:
            raise refuse(FORM, f"Part III line {key}",
                         f"Part III line {key} is not a printed detail row on the 2025 form.",
                         "Use the printed Part III rows 1 through 32 (including 26a through 26e).")
        parsed[key] = _row("III", key, row)
    for key in PART3_ROWS:
        if key in parsed:
            for column in COLUMNS:
                total[column] += parsed[key][column]
    return parsed, total


def _check_line27(row):
    """Line 27 is for items with no differences: columns (a) and (e) only, equal."""
    for column in ("b", "c", "d"):
        if row[column] != ZERO:
            raise refuse(FORM, "Part II line 27",
                         f"Part II line 27 column ({column}) must be zero; line 27 is for items with no differences.",
                         "Report the difference on Part II lines 1 through 24 or on Part III, not on line 27.")
    if row["a"] != row["e"]:
        raise refuse(FORM, "Part II line 27",
                     f"Part II line 27 columns (a) and (e) must be equal ({row['a']} and {row['e']}).",
                     "Enter the same entire amount in columns (a) and (e) of line 27.")


def part2_totals(rows, part3_rows):
    """Part II lines 25, 26, 27 and 28 by column.

    rows: Part II input rows (income rows 1-24 and optional row 27).
    part3_rows: Part III detail rows, used for line 26 (the inverse of line 33).
    """
    parsed, line25 = part2_income_total(rows)
    _, line33 = part3_total(part3_rows)
    line26 = {column: -line33[column] for column in COLUMNS}
    line27 = parsed.get("27", _zero_row())
    _check_line27(line27)
    line28 = {column: line25[column] + line26[column] + line27[column] for column in COLUMNS}
    return parsed, {"25": line25, "26": line26, "27": line27, "28": line28}


def tie_part2(part2_totals_result, *, part1_line11_value, form1120f_line29=None):
    """Printed ties under Part II line 28, returned as diagnostics (empty when tied)."""
    diags = []
    l11 = amount(FORM, "Part I line 11", "Part I line 11", part1_line11_value, signed=True)
    if form1120f_line29 is not None:
        form1120f_line29 = amount(FORM, "Form 1120-F page 5 line 29",
                                  "Form 1120-F page 5 line 29", form1120f_line29, signed=True)
    l28a = part2_totals_result["28"]["a"]
    if l28a != l11:
        diags.append(make(
            "blocker", FORM, "Part II line 28 column (a) / Part I line 11",
            f"Part II line 28 column (a) {l28a} does not equal Part I line 11 {l11}.",
            "Correct the Part I reconciling lines or the Part II detail rows so column (a) equals Part I line 11.",
        ))
    if form1120f_line29 is not None:
        l28e = part2_totals_result["28"]["e"]
        if l28e != form1120f_line29:
            diags.append(make(
                "blocker", FORM, "Part II line 28 column (e) / Form 1120-F page 5 line 29",
                f"Part II line 28 column (e) {l28e} does not equal Form 1120-F page 5 line 29 {form1120f_line29}.",
                "Correct the Part II/Part III tax-return columns so column (e) equals Form 1120-F page 5 line 29.",
            ))
    return diags


def reconcile(*, part1=None, part2=None, part3=None, form1120f_line29=None, reviewed=False):
    """Figure the 2025 Schedule M-3 (Form 1120-F) totals from reviewed inputs.

    part1: {line: signed amount} for Part I lines 4 through 10.
    part2: {line: {"a":..,"b":..,"c":..,"d":..,"e":..}} for Part II detail rows
           (1 through 24 and optional line 27).  None or empty means Parts II and
           III are not completed (Part I and Schedule M-1 path).
    part3: {line: {"a":..,"b":..,"c":..,"d":..,"e":..}} for Part III rows 1-32.
    form1120f_line29: optional reviewed Form 1120-F page 5 line 29 amount for the
           printed line 28 column (e) tie.
    """
    require_reviewed(FORM, "Calculate", reviewed)
    if part1 is not None and type(part1) is not dict:
        raise refuse(FORM, "Part I", "Part I inputs must be a mapping of line numbers to amounts.",
                     "Enter Part I lines 4 through 10 as an object.")
    if part2 is not None and type(part2) is not dict:
        raise refuse(FORM, "Part II", "Part II inputs must be a mapping of line numbers to column rows.",
                     "Enter Part II rows as an object of {line: {a..e}}.")
    if part3 is not None and type(part3) is not dict:
        raise refuse(FORM, "Part III", "Part III inputs must be a mapping of line numbers to column rows.",
                     "Enter Part III rows as an object of {line: {a..e}}.")
    part1 = dict(part1 or {})
    part2 = dict(part2 or {})
    part3 = dict(part3 or {})
    completed = bool(part2 or part3)

    if not part1 and not completed:
        raise refuse(FORM, "Calculate",
                     "No Schedule M-3 (Form 1120-F) inputs were entered.",
                     "Enter Part I lines 4 through 10, or the reviewed Part II and Part III rows.")

    parsed_part1, line11 = part1_line11(part1)
    result = {
        "form": FORM,
        "tax_year": TAX_YEAR,
        "part1": {**parsed_part1, "11": line11},
        "line11": line11,
        "parts_ii_iii_completed": completed,
        "part2_rows": {},
        "part2_totals": None,
        "part3_rows": {},
        "part3_totals": None,
        "form1120f_line29": None,
        "sources": dict(SOURCES),
        "reviewed": True,
    }
    if completed:
        parsed2, totals2 = part2_totals(part2, part3)
        parsed3, total3 = part3_total(part3)
        page5 = None
        if form1120f_line29 is not None:
            label = "Form 1120-F page 5 line 29"
            page5 = amount(FORM, label, label, form1120f_line29, signed=True)
        diags = tie_part2(totals2, part1_line11_value=line11, form1120f_line29=page5)
        if diags:
            raise DiagnosticError(diags[0])
        result.update({
            "part2_rows": parsed2,
            "part2_totals": totals2,
            "part3_rows": parsed3,
            "part3_totals": {"33": total3},
            "form1120f_line29": page5,
        })
    # Screen writeback keys.  Page 1 lines 4 through 9 and line 11 use the
    # printed line keys.  Page 1 line 10 keeps screen key w6 because
    # form_calcs reads that key as an entry line; the adapter still accepts w6.
    # Parts II and III detail rows and totals use the printed line and column
    # keys of the field map.  Part II columns are lower-case (.a-.e); Part III
    # columns are upper-case (.A-.E) so Part II and Part III rows with the same
    # printed line number do not collide in this one lines mapping.
    lines = {key: parsed_part1[key] for key in
             ("4", "5a", "5b", "5c", "5d", "6", "7a", "7b", "8", "9")}
    lines["11"] = line11
    if completed:
        for key, row in parsed2.items():
            for column, value in row.items():
                lines[f"{key}.{column}"] = value
        for key in ("25", "26", "28"):
            for column, value in totals2[key].items():
                lines[f"{key}.{column}"] = value
        for key, row in parsed3.items():
            for column, value in row.items():
                lines[f"{key}.{column.upper()}"] = value
        for column, value in total3.items():
            lines[f"33.{column.upper()}"] = value
    result["lines"] = lines
    return result
