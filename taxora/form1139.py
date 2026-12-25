"""Form 1139 (Rev. December 2025), Corporation Application for Tentative Refund: lines 11-29.

Sources (pinned, data/irs-2025-pdf-sha256.json):
- f1139--2025.pdf, SHA-256 7560f60f51fc34259f95b1083bdfba7748f2a4047752b8cdfc877837960173d5.
- i1139--2025.pdf, SHA-256 3c27b2a8931507cc5dd1c29303c1c7bb322502e6adb06ae856e06b08f4db1ffe.

One pair of columns (before carryback in (a), (c), (e); after carryback in (b), (d), (f))
is completed for each preceding tax year, earliest first, up to three pairs.  Within
each column:
  line 13 = line 11 - line 12
  line 15 = line 13 - line 14
  line 19 = lines 16 + 17 + 18
  line 22 = lines 20 + 21
  line 23 = line 19 - line 22 (not below zero; credits cannot exceed tax before credits)
  line 26 = lines 23 + 24 + 25
Line 27 is the "After carryback" amount from line 26 for each year.
Line 28 is the decrease in tax: line 26 before carryback minus line 27.
Line 29 is a reviewed claim-of-right overpayment under section 1341(b)(1).
The refund total is the sum of line 28 for all years plus line 29.

The form note says to skip lines 11 through 15 when the only claim is an unused
general business credit (line 1c).  ``claim`` carries the reviewed line 1 amounts:
``1a`` NOL, ``1b`` net capital loss, ``1c`` unused general business credit and
``1d`` other (for example, a section 1341(b)(1) claim).  Lines 11-15 are skipped when
neither line 1a nor line 1b is claimed (only 1c and/or 1d).  When lines 11-15 are
needed, lines 11, 12, 14 and 12 are required in both before and after columns.
Line 11, line 13 and line 15 may be negative; line 12 capital loss carryback is
entered as a positive number, and tax and credit input lines are zero or more.

Entered, not computed: the before and after line amounts, the tax and credit figures,
line 29, and direct deposit.  The carryback eligibility facts (farming or insurance
NOL, loss year, waiver elections, ownership-change limits) are reviewed facts outside
this arithmetic; the module does not decide them.  Interest, penalties and payment
application are not part of this module.
"""
from decimal import Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context, amount, money

FORM = "Form 1139"
ZERO = Decimal("0.00")
SOURCES = {
    "f1139--2025.pdf": "7560f60f51fc34259f95b1083bdfba7748f2a4047752b8cdfc877837960173d5",
    "i1139--2025.pdf": "3c27b2a8931507cc5dd1c29303c1c7bb322502e6adb06ae856e06b08f4db1ffe",
}
CLAIM_LINES = ("1a", "1b", "1c", "1d")
INPUT_LINES = ("11", "12", "14", "16", "17", "18", "20", "21", "24", "25")
TAXABLE_LINES = ("11", "12", "14")
NONNEGATIVE = ("12", "14", "16", "17", "18", "20", "21", "24", "25")


def _s(line, value):
    try:
        return money(value if isinstance(value, str) else str(value))
    except ValueError:
        raise refuse(FORM, line, f"Form 1139 line {line} must be an amount with at most two decimals.",
                     f"Enter line {line} as a number such as 1200.50.") from None


def validate_years(columns):
    """Check that a carryback has 1 to 3 year columns, each with before/after mappings."""
    if type(columns) not in (list, tuple) or not 1 <= len(columns) <= 3:
        raise refuse(FORM, "11-28", "Form 1139 has room for one to three preceding tax years.",
                     "Give 1, 2 or 3 year entries, each with before and after amounts.")
    out = []
    for index, column in enumerate(columns, start=1):
        if type(column) is not dict:
            raise refuse(FORM, "11-28", f"Carryback year {index} must be a mapping.",
                         "Give each year as {'label': ..., 'before': {...}, 'after': {...}}.")
        unknown = sorted(set(column) - {"label", "before", "after"})
        if unknown:
            raise refuse(FORM, "11-28", f"Unknown carryback year field {unknown[0]!r}.",
                         "Use only label, before and after for each year.")
        if "label" in column and (type(column["label"]) is not str or len(column["label"]) > 60):
            raise refuse(FORM, "11-28", "The year label must be text of 60 characters or fewer.",
                         "Shorten the year label or leave it out.")
        for side in ("before", "after"):
            if type(column.get(side)) is not dict:
                raise refuse(FORM, side, f"Carryback year {index} needs a {side} carryback mapping.",
                             f"Enter the {side} carryback amounts for this year.")
        out.append(column)
    return out


def _side(values, side, *, active):
    if type(values) is not dict:
        raise refuse(FORM, side, f"The {side} carryback amounts must be a mapping.",
                     f"Enter the {side} carryback line amounts.")
    unknown = sorted(set(values) - set(INPUT_LINES) - set(TAXABLE_LINES))
    if unknown:
        raise refuse(FORM, unknown[0], f"Line {unknown[0]} is not a Form 1139 input line or is computed by the form.",
                     "Enter only lines 11, 12, 14, 16-18, 20, 21, 24 and 25; lines 13, 15, 19, 22, 23 and 26-28 are computed.")
    if active:
        missing = [line for line in TAXABLE_LINES if line not in values]
        if missing:
            raise refuse(FORM, missing[0], f"Form 1139 line {missing[0]} is required when an NOL or net capital loss is carried back.",
                         f"Enter line {missing[0]} in both the before and after columns, using 0 where it does not apply.")
    v = {line: _s(line, values[line]) for line in INPUT_LINES if line in values}
    for line in INPUT_LINES:
        v.setdefault(line, ZERO)
    for line in NONNEGATIVE:
        if v[line] < ZERO:
            raise refuse(FORM, line, f"Form 1139 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l13 = v["11"] - v["12"]
    l15 = l13 - v["14"]
    l19 = v["16"] + v["17"] + v["18"]
    l22 = v["20"] + v["21"]
    l23 = l19 - l22
    if l23 < ZERO:
        raise refuse(FORM, "23", "Form 1139 line 22 credits are more than line 19 tax before credits.",
                     "Check lines 20 and 21; credits allowed for the year cannot exceed the tax on lines 16-18.")
    l26 = l23 + v["24"] + v["25"]
    out = dict(v)
    out.update({"13": l13, "15": l15, "19": l19, "22": l22, "23": l23, "26": l26})
    return out


def calculate(*, columns, claim, claim_of_right_overpayment="0", reviewed):
    """Figure Form 1139 lines 11-29 from reviewed before/after columns and claim lines.

    ``columns``: 1-3 mappings, each ``{"label": str (optional), "before": {line: amount},
    "after": {line: amount}}``.  ``claim``: mapping with line 1a, 1b, 1c and/or 1d amounts.
    ``claim_of_right_overpayment``: line 29 amount (section 1341(b)(1)).
    Returns formatted line strings per column plus ``total_decrease`` and ``refund_total``.
    """
    if reviewed is not True:
        raise refuse(FORM, "n/a", "Form 1139 requires an explicitly reviewed input set.",
                     "Review every carryback year and the claim lines, then mark the input set reviewed.")
    years = validate_years(columns)
    if type(claim) is not dict:
        raise refuse(FORM, "1", "Form 1139 line 1 must be a mapping with 1a, 1b, 1c and/or 1d.",
                     "Enter the NOL, net capital loss, unused general business credit or other claim amounts on line 1.")
    unknown = sorted(set(claim) - set(CLAIM_LINES))
    if unknown:
        raise refuse(FORM, "1", f"Unknown Form 1139 claim line {unknown[0]!r}.",
                     "Use line 1a (NOL), 1b (net capital loss), 1c (unused general business credit) or 1d (other).")
    c = {line: _s(line, claim.get(line, "0")) for line in CLAIM_LINES}
    for line in CLAIM_LINES:
        if c[line] < ZERO:
            raise refuse(FORM, line, f"Form 1139 line {line} cannot be negative.",
                         f"Enter line {line} as zero or a positive amount.")
    l29 = _s("29", claim_of_right_overpayment)
    if l29 < ZERO:
        raise refuse(FORM, "29", "Form 1139 line 29 cannot be negative.",
                     "Enter line 29 as zero or a positive amount.")
    if not any(c.values()) and l29 == ZERO:
        raise refuse(FORM, "1", "Form 1139 needs a claim on line 1 or a claim-of-right amount on line 29.",
                     "Enter line 1a, 1b, 1c or 1d, or line 29, before calculating.")
    active = bool(c["1a"] or c["1b"])
    skipped = not active

    result_columns = []
    total_decrease = ZERO
    for index, year in enumerate(years, start=1):
        with localcontext(arithmetic_context()):
            before = _side(year["before"], "before", active=active)
            after = _side(year["after"], "after", active=active)
            if skipped:
                for line in TAXABLE_LINES:
                    if before[line] != ZERO or after[line] != ZERO:
                        raise refuse(FORM, line,
                                     "Lines 11 through 15 are skipped for an unused general business credit only claim.",
                                     "Leave lines 11-15 blank when line 1a and line 1b are blank.")
                before.update({"11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
                after.update({"11": ZERO, "12": ZERO, "13": ZERO, "14": ZERO, "15": ZERO})
            # Line 27 is the "After carryback" amount from line 26 for each year.
            after["27"] = after["26"]
            # Line 28 is the decrease in tax: line 26 before carryback minus line 27.
            before["28"] = before["26"] - after["27"]
            decrease = before["28"]
            total_decrease += decrease
            label = year.get("label") or f"Year {index}"
            result_columns.append({
                "label": label,
                "before": {str(k): amount(v) for k, v in sorted(before.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "after": {str(k): amount(v) for k, v in sorted(after.items(), key=lambda item: int(item[0]) if item[0].isdigit() else 0)},
                "decrease": amount(decrease),
            })
    refund_total = total_decrease + l29
    return {
        "form": FORM,
        "tax_year": 2025,
        "claim": {line: amount(value) for line, value in c.items()},
        "skip_lines_11_15": skipped,
        "columns": result_columns,
        "line27": [col["after"]["27"] for col in result_columns],
        "line28": [col["before"]["28"] for col in result_columns],
        "line29": amount(l29),
        "total_decrease": amount(total_decrease),
        "refund_total": amount(refund_total),
        "sources": dict(SOURCES),
    }
