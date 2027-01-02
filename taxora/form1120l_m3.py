"""Schedule M-3 (Form 1120-L) reconciliation arithmetic, 2025 filing season.

Sources (pinned in data/irs-2025-pdf-sha256.json):
  - f1120ls3--2021.pdf: Schedule M-3 (Form 1120-L), Rev. December 2021, 3 pages,
    the revision the 2025 instructions say to use.
  - i1120lm3--2025.pdf: Instructions for Schedule M-3 (Form 1120-L), Rev. December 2025.

Printed rules used:
  - Part I line 11: combine lines 4a through 10c (signed amounts; lines 5a and 6a
    are printed in parentheses, so enter those as negative amounts).
  - Part II line 26: combine lines 1 through 25.
  - Part III line 40: combine lines 1 through 39; Part II line 27 is the inverse
    of Part III line 40 ("reporting positive amounts as negative and negative
    amounts as positive").
  - Part II line 28: other items with no differences; columns (b) and (c) must be
    zero and columns (a) and (d) must be equal.
  - Part II line 29a: for all returns other than mixed groups, combine lines 26
    through 28.  Lines 29b and 29c are optional subgroup totals; line 30 combines
    lines 29a through 29c.
  - Printed ties: Part II line 30 column (a) equals Part I line 11; column (d)
    equals Form 1120-L page 1 line 20.

Limits (not invented):
  - Mixed 1120/L/PC groups need the instructions' special line 29a computation;
    this module computes line 29a as lines 26+27+28 only.  It accepts 29b and 29c
    as entered subgroup totals, but a mixed-group preparer must review line 29a.
  - A row left out is blank and counts as zero; a row present with a missing
    column is refused.
  - The form does not state a per-row (a)+(b)+(c)=(d) identity; columns are taken
    as entered and the printed ties are checked.
"""
import json
from decimal import Decimal, localcontext

from taxora.diagnostics import DiagnosticError, make, refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import amount, require_reviewed

FORM = "Schedule M-3 (Form 1120-L)"
TAX_YEAR = 2025
COLUMNS = ("a", "b", "c", "d")
ZERO = Decimal("0.00")

SOURCES = {
    "f1120ls3--2021.pdf": "85e13ce8343e83cfe33248c17650d4a7e5140b27cacb4fdd3a44a011599d9b7b",
    "i1120lm3--2025.pdf": "cb17a3c0788f97f14b7c186ee23d1f6bc6bc9703494e7539cf5fbd3e836f2ac0",
}

PART1_LINES = ("4a", "5a", "5b", "6a", "6b", "7a", "7b", "7c", "8", "9", "10a", "10b", "10c")

PART2_INCOME_ROWS = (
    "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "13", "14",
    "15", "16", "17", "18", "19", "20", "21", "22",
    "23a", "23b", "23c", "23d", "23e", "23f", "23g", "24", "25",
)
PART2_INPUT_ROWS = PART2_INCOME_ROWS + ("28", "29b", "29c")
PART2_COMPUTED = ("26", "27", "29a", "30")

PART3_ROWS = tuple(str(n) for n in range(1, 40))
PART3_COMPUTED = ("40",)


def _row(part, key, value):
    """One printed row as {a,b,c,d: Decimal}; every column is required."""
    where = f"Part {part} line {key}"
    if type(value) is not dict:
        raise refuse(FORM, where, f"{where} must be a mapping of columns (a) through (d).",
                     f"Enter {where} as an object with columns a, b, c and d.")
    normalized = {str(column).strip().lower(): column for column in value}
    unknown = sorted(set(normalized) - set(COLUMNS))
    if unknown:
        raise refuse(FORM, where, f"{where} has unknown column(s): {', '.join(unknown)}.",
                     "Use only columns a, b, c and d.")
    missing = [column for column in COLUMNS if column not in normalized]
    if missing:
        raise refuse(FORM, where,
                     f"{where} is missing column(s): {', '.join(missing)}.",
                     f"Enter every column (a) through (d) for {where}, or leave the row out.")
    out = {}
    for column in COLUMNS:
        label = f"{where} column ({column})"
        out[column] = amount(FORM, label, label, value[normalized[column]], signed=True)
    return out


def _zero_row():
    return {column: ZERO for column in COLUMNS}


def part1_line11(lines=None):
    """Part I line 11: the sum of the signed amounts on lines 4a through 10c."""
    lines = dict(lines or {})
    for key in lines:
        if str(key) not in PART1_LINES:
            raise refuse(FORM, f"Part I line {key}",
                         f"Part I line {key} is not an entry line in the Part I calculation.",
                         "Use lines 4a, 5a, 5b, 6a, 6b, 7a, 7b, 7c, 8, 9, 10a, 10b and 10c; line 11 is computed.")
    parsed = {}
    for raw_key, value in lines.items():
        key = str(raw_key)
        label = f"Part I line {key}"
        if value is None or (isinstance(value, str) and not value.strip()):
            parsed[key] = ZERO
        else:
            parsed[key] = amount(FORM, label, label, value, signed=True)
    for key in PART1_LINES:
        parsed.setdefault(key, ZERO)
    with localcontext(arithmetic_context()):
        total = ZERO
        for key in PART1_LINES:
            total += parsed[key]
    return parsed, total


def part3_total(rows):
    """Part III line 40: lines 1 through 39 combined, by column."""
    rows = dict(rows or {})
    total = _zero_row()
    parsed = {}
    for raw_key, row in rows.items():
        key = str(raw_key)
        if key in PART3_COMPUTED:
            raise refuse(FORM, f"Part III line {key}",
                         f"Part III line {key} is computed; do not enter it.",
                         "Enter the printed Part III detail rows 1 through 39; line 40 is figured here.")
        if key not in PART3_ROWS:
            raise refuse(FORM, f"Part III line {key}",
                         f"Part III line {key} is not a printed detail row on the form.",
                         "Use the printed Part III rows 1 through 39.")
        parsed[key] = _row("III", key, row)
    for key in PART3_ROWS:
        if key in parsed:
            for column in COLUMNS:
                total[column] += parsed[key][column]
    return parsed, total


def part2_income_total(rows):
    """Part II line 26: lines 1 through 25 combined, by column."""
    rows = dict(rows or {})
    total = _zero_row()
    parsed = {}
    for raw_key, row in rows.items():
        key = str(raw_key)
        if key in PART2_COMPUTED:
            raise refuse(FORM, f"Part II line {key}",
                         f"Part II line {key} is computed; do not enter it.",
                         "Enter the detail rows 1 through 25 and the optional other rows 28, 29b and 29c; totals are figured here.")
        if key not in PART2_INPUT_ROWS:
            raise refuse(FORM, f"Part II line {key}",
                         f"Part II line {key} is not a printed detail row on the form.",
                         "Use the printed Part II rows 1 through 25, 28, 29b and 29c.")
        parsed[key] = _row("II", key, row)
    for key in PART2_INCOME_ROWS:
        if key in parsed:
            for column in COLUMNS:
                total[column] += parsed[key][column]
    return parsed, total


def _check_line28(row):
    """Line 28 is for items with no differences: columns (b) and (c) zero, (a) = (d)."""
    for column in ("b", "c"):
        if row[column] != ZERO:
            raise refuse(FORM, "Part II line 28",
                         f"Part II line 28 column ({column}) must be zero; line 28 is for items with no differences.",
                         "Report the difference on Part II lines 1 through 25 or on Part III, not on line 28.")
    if row["a"] != row["d"]:
        raise refuse(FORM, "Part II line 28",
                     f"Part II line 28 columns (a) and (d) must be equal ({row['a']} and {row['d']}).",
                     "Enter the same entire amount in columns (a) and (d) of line 28.")


def part2_totals(rows, part3_rows):
    """Part II lines 26, 27, 29a and 30 (and line 28 as entered), by column."""
    parsed, line26 = part2_income_total(rows)
    _, line40 = part3_total(part3_rows)
    line27 = {column: -line40[column] for column in COLUMNS}
    line28 = parsed.get("28", _zero_row())
    _check_line28(line28)
    line29b = parsed.get("29b", _zero_row())
    line29c = parsed.get("29c", _zero_row())
    line29a = {column: line26[column] + line27[column] + line28[column] for column in COLUMNS}
    line30 = {column: line29a[column] + line29b[column] + line29c[column] for column in COLUMNS}
    return parsed, {"26": line26, "27": line27, "28": line28, "29a": line29a, "30": line30}


def tie_part2(part2_totals_result, *, part1_line11_value, form1120l_line20=None):
    """Printed ties under Part II line 30, returned as diagnostics (empty when tied)."""
    l11 = amount(FORM, "Part I line 11", "Part I line 11", part1_line11_value, signed=True)
    l30a = part2_totals_result["30"]["a"]
    diags = []
    if l30a != l11:
        diags.append(make(
            "blocker", FORM, "Part II line 30 column (a) / Part I line 11",
            f"Part II line 30 column (a) {l30a} does not equal Part I line 11 {l11}.",
            "Correct the Part I reconciling lines or the Part II detail rows so column (a) equals Part I line 11."))
    if form1120l_line20 is not None:
        page20 = amount(FORM, "Form 1120-L page 1 line 20", "Form 1120-L page 1 line 20",
                        form1120l_line20, signed=True)
        l30d = part2_totals_result["30"]["d"]
        if l30d != page20:
            diags.append(make(
                "blocker", FORM, "Part II line 30 column (d) / Form 1120-L page 1 line 20",
                f"Part II line 30 column (d) {l30d} does not equal Form 1120-L page 1 line 20 {page20}.",
                "Correct the Part II/Part III tax-return columns so column (d) equals Form 1120-L page 1 line 20."))
    return diags


def reconcile(*, part1=None, part2=None, part3=None, form1120l_line20=None, reviewed=False):
    """Figure the 2025 Schedule M-3 (Form 1120-L) totals from reviewed inputs.

    part1: {line: signed amount} for Part I lines 4a through 10c.
    part2: {line: {"a":..,"b":..,"c":..,"d":..}} for Part II detail rows
           (1 through 25, and optional 28, 29b, 29c).  None or empty means Parts
           II and III are not completed.
    part3: {line: {"a":..,"b":..,"c":..,"d":..}} for Part III rows 1 through 39.
    form1120l_line20: optional reviewed Form 1120-L page 1 line 20 amount for
           the printed line 30 column (d) tie.
    """
    require_reviewed(FORM, "Calculate", reviewed)
    if part1 is not None and type(part1) is not dict:
        raise refuse(FORM, "Part I", "Part I inputs must be a mapping of line numbers to amounts.",
                     "Enter Part I lines 4a through 10c as an object.")
    if part2 is not None and type(part2) is not dict:
        raise refuse(FORM, "Part II", "Part II inputs must be a mapping of line numbers to column rows.",
                     "Enter Part II rows as an object of {line: {a..d}}.")
    if part3 is not None and type(part3) is not dict:
        raise refuse(FORM, "Part III", "Part III inputs must be a mapping of line numbers to column rows.",
                     "Enter Part III rows as an object of {line: {a..d}}.")
    part1 = dict(part1 or {})
    part2 = dict(part2 or {})
    part3 = dict(part3 or {})
    completed = bool(part2 or part3)

    if not part1 and not completed:
        raise refuse(FORM, "Calculate", "No Schedule M-3 (Form 1120-L) inputs were entered.",
                     "Enter Part I lines 4a through 10c, or the reviewed Part II and Part III rows.")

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
        "form1120l_line20": None,
        "sources": dict(SOURCES),
        "reviewed": True,
    }
    if completed:
        parsed2, totals2 = part2_totals(part2, part3)
        parsed3, total3 = part3_total(part3)
        page20 = None
        if form1120l_line20 is not None:
            label = "Form 1120-L page 1 line 20"
            page20 = amount(FORM, label, label, form1120l_line20, signed=True)
        diags = tie_part2(totals2, part1_line11_value=line11, form1120l_line20=page20)
        if diags:
            raise DiagnosticError(diags[0])
        result.update({
            "part2_rows": parsed2,
            "part2_totals": totals2,
            "part3_rows": parsed3,
            "part3_totals": {"40": total3},
            "form1120l_line20": page20,
        })
    # Writeback keys, matching the checked field map:
    #   page 1: 4a..10c and 11;
    #   page 2 (Part II): line.column with lower-case column letters;
    #   page 3 (Part III): line.COLUMN with upper-case column letters so Part II
    #   and Part III rows with the same printed line number never collide.
    lines = {key: parsed_part1[key] for key in PART1_LINES}
    lines["11"] = line11
    if completed:
        for key, row in parsed2.items():
            for column, value in row.items():
                lines[f"{key}.{column}"] = value
        for key in ("26", "27", "28", "29a", "29b", "29c", "30"):
            row = totals2.get(key)
            if row is None:
                continue
            for column, value in row.items():
                lines[f"{key}.{column}"] = value
        for key, row in parsed3.items():
            for column, value in row.items():
                lines[f"{key}.{column.upper()}"] = value
        for column, value in total3.items():
            lines[f"40.{column.upper()}"] = value
    result["lines"] = lines
    return result


def _mapping(value, label):
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            raise refuse(FORM, "Calculate", f"{label} must be a JSON object.", f"Enter {label} as a JSON object.") from None
    if value is None:       # a JSON "null" answer means no rows
        return {}
    if not isinstance(value, dict):
        raise refuse(FORM, "Calculate", f"{label} must be a JSON object.", f"Enter {label} as a JSON object.")
    return value


_ANSWER_KEYS = ("part1", "part2", "part3", "form1120l_line20")


def calculate(entries, answers):
    """Adapter for form_calcs/workspace: screen Part I lines + reviewed JSON rows."""
    entries = entries or {}
    answers = answers or {}
    if not isinstance(entries, dict) or not isinstance(answers, dict):
        raise refuse(FORM, "Calculate", "Schedule M-3 (Form 1120-L) inputs are invalid.", "Re-enter the form.")
    extra = sorted(set(answers) - set(_ANSWER_KEYS))
    if extra:
        raise refuse(FORM, "Calculate", "Unknown Calculate answer(s): " + ", ".join(extra) + ".",
                     "Remove the unknown answer keys or correct their names.")
    part1 = {}
    for line in PART1_LINES:
        value = entries.get(line)
        if value is not None and str(value).strip() != "":
            part1[line] = str(value).strip()
    if answers.get("part1") is not None:
        for line, value in _mapping(answers["part1"], f"{FORM} part1").items():
            key = str(line)
            if key in part1 and str(part1[key]).strip() != str(value).strip():
                raise refuse(FORM, f"Part I line {key}",
                             f"Part I line {key} is entered both on the screen and in answers['part1'] with different amounts.",
                             "Enter the line once, or make both amounts equal.")
            part1[key] = value
    return reconcile(
        part1=part1,
        part2=_mapping(answers.get("part2"), f"{FORM} part2"),
        part3=_mapping(answers.get("part3"), f"{FORM} part3"),
        form1120l_line20=answers.get("form1120l_line20"),
        reviewed=True,
    )
