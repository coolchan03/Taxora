"""Form 1065 (2025) page 1, lines 1a through 23: income, deductions and ordinary business income.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1065 (references/federal/irs/2025/f1065--2025.pdf), page 1.
  U.S. government work. Line 16c's caption is not in the extracted PDF text; it is marked as such below.
- OpenTaxSolver has no Form 1065 code; nothing is copied from it.

Arithmetic, as printed:
  1c  = 1a - 1b
  3   = 1c - 2
  8   = 3 + 4 + 5 + 6 + 7                 ("Combine lines 3 through 7")
  16c = 16a - 16b
  22  = 9 + 10 + 11 + 12 + 13 + 14 + 15 + 16c + 17 + 18 + 19 + 20 + 21   (far right column, lines 9 through 21)
  23  = 8 - 22

Rules:
- Every printed input is entered explicitly; blanks are never treated as zero. A dependent total is left None
  and the missing input is named.
- Only trade or business income and expenses belong on lines 1a through 23 (printed caution).
- Guaranteed payments (line 10), section 179-type limits, and the other limits that the instructions apply to
  deductions are not computed here. Schedules K and K-1 are separate items.
"""
from decimal import Decimal

from taxora.money import money

INPUT_LINES = ("1a", "1b", "2", "4", "5", "6", "7", "9", "10", "11", "12", "13", "14", "15",
               "16a", "16b", "17", "18", "19", "20", "21")
COMPUTED_LINES = ("1c", "3", "8", "16c", "22", "23")
INCOME_8 = ("4", "5", "6", "7")          # line 8 = line 3 + these
DEDUCTIONS_22 = ("9", "10", "11", "12", "13", "14", "15", "17", "18", "19", "20", "21")  # plus 16c

PAGE1_LINES = (
    ("1a", "Gross receipts or sales"),
    ("1b", "Less returns and allowances"),
    ("1c", "Balance"),
    ("2", "Cost of goods sold (attach Form 1125-A)"),
    ("3", "Gross profit. Subtract line 2 from line 1c"),
    ("4", "Ordinary income (loss) from other partnerships, estates, and trusts (attach statement)"),
    ("5", "Net farm profit (loss) (attach Schedule F (Form 1040))"),
    ("6", "Net gain (loss) from Form 4797, Part II, line 17 (attach Form 4797)"),
    ("7", "Other income (loss) (attach statement)"),
    ("8", "Total income (loss). Combine lines 3 through 7"),
    ("9", "Salaries and wages (other than to partners) (less employment credits)"),
    ("10", "Guaranteed payments to partners"),
    ("11", "Repairs and maintenance"),
    ("12", "Bad debts"),
    ("13", "Rent"),
    ("14", "Taxes and licenses"),
    ("15", "Interest (see instructions)"),
    ("16a", "Depreciation (if required, attach Form 4562)"),
    ("16b", "Less depreciation reported on Form 1125-A and elsewhere on return"),
    ("16c", "Balance (caption not verified in the extracted PDF text; line 16a minus line 16b)"),
    ("17", "Depletion (Do not deduct oil and gas depletion.)"),
    ("18", "Retirement plans, etc"),
    ("19", "Employee benefit programs"),
    ("20", "Energy efficient commercial buildings deduction (attach Form 7205)"),
    ("21", "Other deductions (attach statement)"),
    ("22", "Total deductions. Add the amounts shown in the far right column for lines 9 through 21"),
    ("23", "Ordinary business income (loss). Subtract line 22 from line 8"),
)

_KEYS = {k for k, _ in PAGE1_LINES}


class Form1065Error(ValueError):
    """Raised for a key that is not a page 1 line of Form 1065."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _sum(values, keys):
    total = Decimal("0.00")
    for k in keys:
        if values.get(k) is None:
            return None
        total += _m(values[k])
    return total


def compute_page1(values):
    """Return (lines, incomplete). lines maps printed keys to Decimal or None; incomplete names missing inputs."""
    for k in values:
        if k not in set(INPUT_LINES):
            raise Form1065Error(f"Form 1065 page 1 line {k!r} is not an input line of this module.")
    incomplete = [k for k in INPUT_LINES if values.get(k) is None]
    out = {}
    out["1c"] = None if values.get("1a") is None or values.get("1b") is None else _m(values["1a"]) - _m(values["1b"])
    out["3"] = None if out["1c"] is None or values.get("2") is None else out["1c"] - _m(values["2"])
    income = _sum(values, INCOME_8)
    out["8"] = None if out["3"] is None or income is None else out["3"] + income
    out["16c"] = None if values.get("16a") is None or values.get("16b") is None \
        else _m(values["16a"]) - _m(values["16b"])
    ded = _sum(values, DEDUCTIONS_22)
    out["22"] = None if ded is None or out["16c"] is None else ded + out["16c"]
    out["23"] = None if out["8"] is None or out["22"] is None else out["8"] - out["22"]
    return out, incomplete
