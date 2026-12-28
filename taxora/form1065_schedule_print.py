"""Text previews of 2025 Form 1065 Schedules L, M-1 and M-2.

Captions are quoted from the printed 2025 Form 1065, read from the IRS
Assurance Testing System scenario copy of Form 1065 (2025) at
https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf (read 2026-12-14),
and match the pinned f1065--2025.pdf (SHA-256 0f19f556...). Amounts come only
from the existing calculators in taxora.form1065_schedules; this module adds
layout, never arithmetic. Every printed line is required; a missing amount is
refused rather than printed as zero. These are text previews, not fileable forms.
"""
import inspect

from taxora.form1065_schedules import m1_1065, m2_1065, schedule_l_1065
from .diagnostics import refuse

SOURCE = "Form 1065 (2025), IRS ATS scenario copy https://www.irs.gov/pub/irs-wi/ty25-f1065-ats-scenario-a.pdf"

SCHEDULE_L_CAPTIONS = (
    ("1", "Cash"),
    ("2a", "Trade notes and accounts receivable"),
    ("2b", "Less allowance for bad debts"),
    ("3", "Inventories"),
    ("4", "U.S. Government obligations"),
    ("5", "Tax-exempt securities"),
    ("6", "Other current assets (attach statement)"),
    ("7a", "Loans to partners (or persons related to partners)"),
    ("7b", "Mortgage and real estate loans"),
    ("8", "Other investments (attach statement)"),
    ("9a", "Buildings and other depreciable assets"),
    ("9b", "Less accumulated depreciation"),
    ("10a", "Depletable assets"),
    ("10b", "Less accumulated depletion"),
    ("11", "Land (net of any amortization)"),
    ("12a", "Intangible assets (amortizable only)"),
    ("12b", "Less accumulated amortization"),
    ("13", "Other assets (attach statement)"),
    ("14", "Total assets"),
    ("15", "Accounts payable"),
    ("16", "Mortgages, notes, bonds payable in less than 1 year"),
    ("17", "Other current liabilities (attach statement)"),
    ("18", "All nonrecourse loans"),
    ("19a", "Loans from partners (or persons related to partners)"),
    ("19b", "Mortgages, notes, bonds payable in 1 year or more"),
    ("20", "Other liabilities (attach statement)"),
    ("21", "Partners' capital accounts"),
    ("22", "Total liabilities and capital"),
)

# Gross lines print in the inner column; the contra line carries the net in the outer column.
_GROSS = {"2a", "9a", "10a", "12a"}
_CONTRA_NET = {"2b": "2", "9b": "9", "10b": "10", "12b": "12"}

SCHEDULE_M1_CAPTIONS = (
    ("1", "Net income (loss) per books"),
    ("2", "Income included on Schedule K, lines 1, 2, 3c, 5, 6a, 7, 8, 9a, 10, and 11, "
          "not recorded on books this year (itemize):"),
    ("3", "Guaranteed payments (other than health insurance)"),
    ("4", "Expenses recorded on books this year not included on Schedule K, lines 1 "
          "through 13e, and 21 (itemize):"),
    ("4a", "Depreciation $"),
    ("4b", "Travel and entertainment $"),
    ("5", "Add lines 1 through 4"),
    ("6", "Income recorded on books this year not included on Schedule K, lines 1 "
          "through 11 (itemize):"),
    ("6a", "Tax-exempt interest $"),
    ("7", "Deductions included on Schedule K, lines 1 through 13e, and 21, not charged "
          "against book income this year (itemize):"),
    ("7a", "Depreciation $"),
    ("8", "Add lines 6 and 7"),
    ("9", "Income (loss) (Analysis of Net Income (Loss) per Return, line 1). "
          "Subtract line 8 from line 5"),
)

SCHEDULE_M2_CAPTIONS = (
    ("1", "Balance at beginning of year"),
    ("2a", "Capital contributed: Cash"),
    ("2b", "Capital contributed: Property"),
    ("3", "Net income (loss) (see instructions)"),
    ("4", "Other increases (itemize):"),
    ("5", "Add lines 1 through 4"),
    ("6a", "Distributions: Cash"),
    ("6b", "Distributions: Property"),
    ("7", "Other decreases (itemize):"),
    ("8", "Add lines 6 and 7"),
    ("9", "Balance at end of year. Subtract line 8 from line 5"),
)


def _fmt(value):
    return "" if value is None else f"{value:.2f}"


def _wrap(caption, width):
    words, lines, cur = caption.split(), [], ""
    for word in words:
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}".strip()
    lines.append(cur)
    return lines


def _schedule_l_columns(lines):
    """Map computed lines to the printed inner/outer columns for one period."""
    cols = {}
    for key, _ in SCHEDULE_L_CAPTIONS:
        if key in _GROSS:
            cols[key] = (lines[key], None)
        elif key in _CONTRA_NET:
            cols[key] = (lines[key], lines[_CONTRA_NET[key]])
        else:
            cols[key] = (None, lines[key])
    return cols


def schedule_l_print(*, beginning: dict, end: dict, tax_year: int = 2025) -> dict:
    """Compute both Schedule L periods and lay them out in columns (a)-(d).

    `beginning` and `end` each hold `assets` and `liabilities_capital` exactly as
    schedule_l_1065 takes them.
    """
    periods = {}
    for name, data in (("beginning", beginning), ("end", end)):
        if type(data) is not dict or set(data) != {"assets", "liabilities_capital"}:
            raise refuse('Form 1065', 'n/a', f"Schedule L {name} of year needs assets and liabilities_capital.", f"Schedule L {name} of year needs assets and liabilities_capital.")
        periods[name] = schedule_l_1065(assets=data["assets"], liabilities_capital=data["liabilities_capital"],
                                        tax_year=tax_year)
    b = _schedule_l_columns(periods["beginning"]["lines"])
    e = _schedule_l_columns(periods["end"]["lines"])
    rows = [{"line": key, "caption": caption, "a": b[key][0], "b": b[key][1],
             "c": e[key][0], "d": e[key][1]} for key, caption in SCHEDULE_L_CAPTIONS]
    diagnostics = periods["beginning"]["diagnostics"] + periods["end"]["diagnostics"]
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) Schedule L, printed f1065--2024.pdf page 6")
    return {"schedule": "Schedule L", "rows": rows,
            "balanced": periods["beginning"]["balanced"] and periods["end"]["balanced"],
            "diagnostics": diagnostics, "source": source}


def render_schedule_l(model: dict, tax_year: int = 2025) -> str:
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule L printing supports tax years 2024 and 2025.", "Form 1065 Schedule L printing supports tax years 2024 and 2025.")
    out = [f"Form 1065 ({tax_year}) Schedule L  Balance Sheets per Books",
           f"{'':>4}  {'':<44} {'Beginning of tax year':^27} {'End of tax year':^27}",
           f"{'':>4}  {'Assets':<44} {'(a)':>13} {'(b)':>13} {'(c)':>13} {'(d)':>13}",
           "-" * 108]
    for row in model["rows"]:
        if row["line"] == "15":
            out.append(f"{'':>4}  Liabilities and Capital")
        parts = _wrap(row["caption"], 44)
        for i, part in enumerate(parts):
            if i < len(parts) - 1:
                out.append(f"{row['line'] if i == 0 else '':>4}  {part:<44}")
            else:
                out.append(f"{row['line'] if i == 0 else '':>4}  {part:<44} "
                           f"{_fmt(row['a']):>13} {_fmt(row['b']):>13} {_fmt(row['c']):>13} {_fmt(row['d']):>13}")
    if not model["balanced"]:
        out.append("Line 14 does not equal line 22 in at least one column; see diagnostics.")
    out.append("Text preview only; not a fileable government copy.")
    return "\n".join(out) + "\n"


def _render_lines(title, captions, values):
    out = [title, "-" * 96]
    for key, caption in captions:
        parts = _wrap(caption, 70)
        for i, part in enumerate(parts):
            label = key if i == 0 else ""
            if i < len(parts) - 1:
                out.append(f"{label:>4}  {part}")
            else:
                out.append(f"{label:>4}  {part:<70} {_fmt(values[key]):>18}")
    out.append("Text preview only; not a fileable government copy.")
    return "\n".join(out) + "\n"


def _call(fn, label, inputs):
    names = set(inspect.signature(fn).parameters)
    unknown = sorted(set(inputs) - names)
    if unknown:
        raise refuse('Form 1065', 'n/a', f"{label} input has unknown field {unknown[0]!r}.", f"{label} input has unknown field {unknown[0]!r}.")
    return fn(**inputs)


def schedule_m1_print(*, tax_year: int = 2025, **inputs) -> dict:
    """Run m1_1065 with its own keyword names and keep every printed line."""
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule M-1 printing supports tax years 2024 and 2025.", "Form 1065 Schedule M-1 printing supports tax years 2024 and 2025.")
    lines = _call(m1_1065, "Schedule M-1", inputs)
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) Schedule M-1, printed f1065--2024.pdf page 6")
    return {"schedule": "Schedule M-1", "lines": lines, "source": source}


def render_schedule_m1(model: dict, tax_year: int = 2025) -> str:
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule M-1 printing supports tax years 2024 and 2025.", "Form 1065 Schedule M-1 printing supports tax years 2024 and 2025.")
    return _render_lines(f"Form 1065 ({tax_year}) Schedule M-1  Reconciliation of Income (Loss) per Books "
                         "With Analysis of Net Income (Loss) per Return", SCHEDULE_M1_CAPTIONS, model["lines"])


def schedule_m2_print(*, tax_year: int = 2025, **inputs) -> dict:
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule M-2 printing supports tax years 2024 and 2025.", "Form 1065 Schedule M-2 printing supports tax years 2024 and 2025.")
    names = set(inspect.signature(m2_1065).parameters)
    if set(inputs) != names:
        raise refuse('Form 1065', 'n/a', "Schedule M-2 input needs every printed line: " + ", ".join(sorted(names)) + ".", "Schedule M-2 input needs every printed line: " + ", ".join(sorted(names)) + ".")
    lines = m2_1065(**inputs)
    source = (SOURCE if tax_year == 2025 else
              "Form 1065 (2024) Schedule M-2, printed f1065--2024.pdf page 6")
    return {"schedule": "Schedule M-2", "lines": lines, "source": source}


def render_schedule_m2(model: dict, tax_year: int = 2025) -> str:
    if type(tax_year) is not int or tax_year not in (2024, 2025):
        raise refuse('Form 1065', 'n/a', "Form 1065 Schedule M-2 printing supports tax years 2024 and 2025.", "Form 1065 Schedule M-2 printing supports tax years 2024 and 2025.")
    return _render_lines(f"Form 1065 ({tax_year}) Schedule M-2  Analysis of Partners' Capital Accounts",
                         SCHEDULE_M2_CAPTIONS, model["lines"])
