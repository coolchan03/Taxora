"""Georgia 2025 Schedule 3 (Form 500), Part-Year and Nonresident: lines 1-14.

Sources (pinned in data/ga-2025-sources-sha256.json): 2025 IT-511 Instructions Booklet
(`it511.pdf`, SHA-256 ae43633e68ca423609607b0f93b1ebcd6056bce06ffb91829c448292e48a693f),
pages 26-28 (Schedule 3 line instructions), page 27 (the printed worked example), page 16
(Form 500 line 9 note: part-year residents and nonresidents skip lines 9-14 and follow the
Schedule 3 instructions on page 26) and page 17 (Form 500 line 15a: enter Schedule 3,
line 14).

  Lines 1-4: income by column.  Column A = income as if a Georgia resident; column B =
  income not taxable to Georgia; column C = Georgia taxable income.  Column A must equal
  column B plus column C on every line.  Line 5 = total of lines 1-4 in each column.
  Lines 6-7: adjustments (line 6 = total adjustments from Form 1040; line 7 = total
  adjustments from Form 500, Schedule 1), entered signed.  Line 8 = line 5 less line 6
  plus line 7 in each column.
  Line 9: line 8, column C divided by line 8, column A, as a percentage rounded half up
  to two decimals (the page 27 example prints 39,093 / 49,500 = 78.98%).  Printed edge
  rules: 100% when the adjusted Federal AGI (column A) is zero or negative, including
  when both are zero or negative; 0% when column A is positive and the Georgia AGI
  (column C) is zero or negative; the percentage is never negative and never above 100%.
  Lines 10-12: line 10 is the standard deduction by filing status ($24,000 married filing
  jointly; $12,000 single, married filing separately, head of household or qualifying
  surviving spouse), or, when itemizing, the Federal Schedule A amount reduced by income
  taxes paid to other states and expenses for the production of non-Georgia income
  (given as itemized_deductions less itemized_reduction).  Line 11 = the number on Form
  500 line 7c (dependents) x $4,000.  Line 12 = line 10 + line 11.
  Line 13 = line 12 x the line 9 percentage, rounded half up to the whole dollar (the
  page 27 example: 16,000 x 78.98% = 12,636.80 -> 12,637).
  Line 14 = line 8, column C less line 13: Georgia taxable income before Georgia NOL,
  entered on Form 500 line 15a.

Entered, not computed: the column amounts, the itemizing election and the line 10 amount.
Refused (ValueError): an unreviewed input, an unknown filing status, a missing line or
column, column A not equal to column B plus column C, a negative deduction or reduction,
a reduction above the itemized deductions, a negative or non-whole dependent count.
The Form 500 line 18 part-year worksheet is `state_ga_other_state_credit.part_year_credit`;
Form 500 line 17's end-of-year residency test and line 19's 183-day/last-day test are
Form 500 facts handled in `taxora/state_ga_form500.py`.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from taxora.release_scope import require_state_package
from .diagnostics import refuse

ZERO = Decimal("0.00")
HUNDRED = Decimal("100")
PERCENT = Decimal("0.01")
WHOLE = Decimal("1")
STANDARD = {"mfj": Decimal("24000"), "single": Decimal("12000"), "mfs": Decimal("12000"), "hoh": Decimal("12000"),
            "qss": Decimal("12000")}
DEPENDENT_EXEMPTION = Decimal("4000")
INCOME_LINES = ("1", "2", "3", "4")
INPUT_LINES = ("1", "2", "3", "4", "6", "7")
SOURCE = ("2025 IT-511 Instructions Booklet, pages 26-28 (it511.pdf, "
          "sha256 ae43633e68ca423609607b0f93b1ebcd6056bce06ffb91829c448292e48a693f)")


def _a(label, v):
    try:
        return money(v if isinstance(v, str) else str(v))
    except ValueError as exc:
        raise refuse('State GA Schedule3', 'n/a', f"Georgia Schedule 3 {label}: {exc}", f"Georgia Schedule 3 {label}: {exc}") from None


def _columns(line, raw):
    """Resolve columns a, b and c for one line from any two of them (or column a alone when zero)."""
    if type(raw) is not dict:
        raise refuse('State GA Schedule3', 'see message', f"Georgia Schedule 3 line {line} must be a mapping of columns a, b and c.", f"Georgia Schedule 3 line {line} must be a mapping of columns a, b and c.")
    unknown = sorted(set(raw) - {"a", "b", "c"})
    if unknown:
        raise refuse('State GA Schedule3', 'see message', f"Georgia Schedule 3 line {line} has unknown column(s): {', '.join(unknown)}.", f"Georgia Schedule 3 line {line} has unknown column(s): {', '.join(unknown)}.")
    if not raw:
        raise refuse('State GA Schedule3', 'see message', f"Georgia Schedule 3 line {line} has no columns; give zero explicitly.", f"Georgia Schedule 3 line {line} has no columns; give zero explicitly.")
    vals = {col: _a(f"line {line} column ({col.upper()})", value) for col, value in raw.items()}
    if len(vals) == 3:
        if vals["a"] != vals["b"] + vals["c"]:
            raise refuse('State GA Schedule3', 'see message', f"Georgia Schedule 3 line {line}: column A must equal column B plus column C "
                             f"({vals['a']} is not {vals['b']} + {vals['c']}).", f"Georgia Schedule 3 line {line}: column A must equal column B plus column C "
                             f"({vals['a']} is not {vals['b']} + {vals['c']}).")
        return vals
    if len(vals) == 2:
        if "a" in vals and "b" in vals:
            vals["c"] = vals["a"] - vals["b"]
        elif "a" in vals and "c" in vals:
            vals["b"] = vals["a"] - vals["c"]
        else:
            vals["a"] = vals["b"] + vals["c"]
        return vals
    if "a" in vals and vals["a"] == 0:
        return {"a": ZERO, "b": ZERO, "c": ZERO}
    raise refuse('State GA Schedule3', 'see message', f"Georgia Schedule 3 line {line}: give at least two of columns A, B and C, or column A alone "
                     "when it is zero.", f"Georgia Schedule 3 line {line}: give at least two of columns A, B and C, or column A alone "
                     "when it is zero.")


def _ratio(adjusted_federal, georgia_agi):
    """Line 9 percentage from the printed page 26 edge rules, rounded to two decimals half up."""
    if adjusted_federal <= 0:
        return HUNDRED
    if georgia_agi <= 0:
        return ZERO
    pct = (georgia_agi / adjusted_federal * HUNDRED).quantize(PERCENT, rounding=ROUND_HALF_UP)
    return min(HUNDRED, pct)


def compute_schedule3(*, status, lines, itemizing=False, itemized_deductions=None, itemized_reduction="0",
                      dependents=0, reviewed=False):
    """Figure Georgia Form 500 Schedule 3 lines 1-14 for a part-year resident or nonresident.

    ``lines`` maps each of lines "1", "2", "3", "4", "6" and "7" to a dict with at least two
    of columns "a", "b" and "c" (the third is computed; all three must satisfy a = b + c).
    ``dependents`` is the number on Form 500 line 7c.  ``itemizing`` selects itemized
    deductions for line 10 (``itemized_deductions`` less ``itemized_reduction``); otherwise
    line 10 is the standard deduction for ``status``.
    """
    require_state_package("GA")
    if reviewed is not True:
        raise refuse('State GA Schedule3', 'n/a', "Georgia Schedule 3 input must be reviewed.", "Georgia Schedule 3 input must be reviewed.")
    if type(status) is not str or status not in STANDARD:
        raise refuse('State GA Schedule3', 'n/a', "Georgia Schedule 3 status must be single, mfj, mfs, hoh or qss.", "Georgia Schedule 3 status must be single, mfj, mfs, hoh or qss.")
    if type(itemizing) is not bool:
        raise refuse('State GA Schedule3', 'n/a', "Georgia Schedule 3 itemizing must be true or false.", "Georgia Schedule 3 itemizing must be true or false.")
    if type(lines) is not dict:
        raise refuse('State GA Schedule3', '1', "Georgia Schedule 3 lines must be a mapping of lines 1, 2, 3, 4, 6 and 7.", "Georgia Schedule 3 lines must be a mapping of lines 1, 2, 3, 4, 6 and 7.")
    missing = [k for k in INPUT_LINES if k not in lines]
    extra = sorted(set(lines) - set(INPUT_LINES))
    if missing:
        raise refuse('State GA Schedule3', 'n/a', f"Georgia Schedule 3 line(s) {', '.join(missing)} are missing; enter zero explicitly.", f"Georgia Schedule 3 line(s) {', '.join(missing)} are missing; enter zero explicitly.")
    if extra:
        raise refuse('State GA Schedule3', '5', f"Georgia Schedule 3 line(s) {', '.join(extra)} are not entered; lines 5 and 8-14 are "
                         "computed here.", f"Georgia Schedule 3 line(s) {', '.join(extra)} are not entered; lines 5 and 8-14 are "
                         "computed here.")
    rows = {k: _columns(k, lines[k]) for k in INPUT_LINES}
    line5 = {col: sum((rows[k][col] for k in INCOME_LINES), ZERO) for col in ("a", "b", "c")}
    line8 = {col: line5[col] - rows["6"][col] + rows["7"][col] for col in ("a", "b", "c")}
    if line5["a"] != line5["b"] + line5["c"] or line8["a"] != line8["b"] + line8["c"]:
        raise refuse('State GA Schedule3', 'n/a', "Georgia Schedule 3: column A must equal column B plus column C on every line.", "Georgia Schedule 3: column A must equal column B plus column C on every line.")
    if isinstance(dependents, bool) or type(dependents) is not int or dependents < 0:
        raise refuse('State GA Schedule3', '7c', "Georgia Schedule 3 dependents (Form 500 line 7c) must be a non-negative whole number.", "Georgia Schedule 3 dependents (Form 500 line 7c) must be a non-negative whole number.")
    reduction = _a("line 10 reduction", itemized_reduction)
    if itemizing:
        if itemized_deductions is None:
            raise refuse('State GA Schedule3', '10', "Georgia Schedule 3 line 10: enter the itemized deduction amount, or choose the standard "
                             "deduction.", "Georgia Schedule 3 line 10: enter the itemized deduction amount, or choose the standard "
                             "deduction.")
        federal_schedule_a = _a("line 10 itemized deductions", itemized_deductions)
        if reduction < 0:
            raise refuse('State GA Schedule3', '10', "Georgia Schedule 3 line 10: the reduction cannot be negative.", "Georgia Schedule 3 line 10: the reduction cannot be negative.")
        if reduction > federal_schedule_a:
            raise refuse('State GA Schedule3', '10', "Georgia Schedule 3 line 10: the reduction for income taxes paid to other states and "
                             "expenses for the production of non-Georgia income cannot exceed the Federal Schedule A "
                             "amount.", "Georgia Schedule 3 line 10: the reduction for income taxes paid to other states and "
                             "expenses for the production of non-Georgia income cannot exceed the Federal Schedule A "
                             "amount.")
        line10 = federal_schedule_a - reduction
    else:
        if itemized_deductions is not None or reduction != 0:
            raise refuse('State GA Schedule3', '10', "Georgia Schedule 3 line 10: give itemized deductions only when itemizing is true.", "Georgia Schedule 3 line 10: give itemized deductions only when itemizing is true.")
        line10 = STANDARD[status]
    line11 = DEPENDENT_EXEMPTION * dependents
    line12 = line10 + line11
    line9 = _ratio(line8["a"], line8["c"])
    line13 = (line12 * line9 / HUNDRED).quantize(WHOLE, rounding=ROUND_HALF_UP)
    line14 = line8["c"] - line13
    return {"line1": rows["1"], "line2": rows["2"], "line3": rows["3"], "line4": rows["4"], "line5": line5,
            "line6": rows["6"], "line7": rows["7"], "line8": line8, "line9": line9, "itemizing": itemizing,
            "line10": line10, "line11": line11, "line12": line12, "line13": line13, "line14": line14,
            "source": SOURCE}
