"""Form 1120 (2025) Schedule J, Tax Computation and Payment, lines 1a through 12.

Sources and licence:
- Line numbers and captions: the printed 2025 Form 1120 (references/federal/irs/2025/f1120--2025.pdf), page with
  Schedule J. U.S. government work.
- OpenTaxSolver has no Form 1120 or Schedule J code; nothing is copied from it.

Tax rate: IRC section 11(b), 21% flat for tax years beginning after 2017. Line 1a is 21% of page 1, line 30
(taxable income), with negative taxable income giving zero. The rate is applied to the amount rounded to cents,
half up, as in taxora/form1120_chain.py.

Arithmetic, as printed:
  1a..1z: entered by line; line 2 = sum of lines 1a through 1z
  4  = 2 + 3
  6  = 5a + 5b + 5c + 5d + 5e + 5f
  7  = 4 - 6
  10 = 9a + ... + 9z (all printed 9 lines)
  11a = 7 + 8 + 10
  12 = 11a - (11b + 11c); must equal page 1, line 31 when entered

Rules:
- Every printed input line is entered explicitly; blanks are never zero. A dependent total is left None.
- Credits on 5a through 5f are summed as printed. They are not checked against Forms 1118, 3800, 8834, 8827, 8912 or
  8978; those forms are not built here.
- Schedule J lines 13 through 23 (payments) are outside this module.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

CORPORATE_RATE = Decimal("0.21")
CENT = Decimal("0.01")

INPUT_1 = ("1b", "1c", "1d", "1e", "1f", "1g", "1z")
INPUT_5 = ("5a", "5b", "5c", "5d", "5e", "5f")
INPUT_9 = ("9a", "9b", "9c", "9d", "9e", "9f", "9g", "9z")
INPUT_OTHER = ("3", "8", "11b", "11c")

SCHEDULE_J_LINES = (
    ("1a", "Income tax (see instructions)"),
    ("1b", "Tax from Form 1120-L (see instructions)"),
    ("1c", "Section 1291 tax from Form 8621"),
    ("1d", "Tax adjustment from Form 8978"),
    ("1e", "Additional tax under section 197(f)"),
    ("1f", "Base erosion minimum tax from Form 8991"),
    ("1g", "Amount from Form 4255, Part I, line 3, column (q)"),
    ("1z", "Other chapter 1 tax"),
    ("2", "Total income tax. Add lines 1a through 1z"),
    ("3", "Corporate alternative minimum tax from Form 4626, Part II, line 13 (attach Form 4626)"),
    ("4", "Add lines 2 and 3"),
    ("5a", "Foreign tax credit (attach Form 1118)"),
    ("5b", "Credit from Form 8834 (see instructions)"),
    ("5c", "General business credit (see instructions--attach Form 3800)"),
    ("5d", "Credit for prior year minimum tax (attach Form 8827)"),
    ("5e", "Bond credits from Form 8912"),
    ("5f", "Adjustment from Form 8978"),
    ("6", "Total credits. Add lines 5a through 5f"),
    ("7", "Subtract line 6 from line 4"),
    ("8", "Personal holding company tax (attach Schedule PH (Form 1120))"),
    ("9a", "Amount from Form 4255, Part I, line 3, column (r)"),
    ("9b", "Recapture of low-income housing credit (attach Form 8611)"),
    ("9c", "Completed long-term contract look-back interest due (attach Form 8697)"),
    ("9d", "Interest due under the look-back method--income forecast method (attach Form 8866)"),
    ("9e", "Alternative tax on qualifying shipping activities (attach Form 8902)"),
    ("9f", "Interest/tax due under section 453A(c)"),
    ("9g", "Interest/tax due under section 453(l)"),
    ("9z", "Other (see instructions--attach statement)"),
    ("10", "Total. Add lines 9a through 9z"),
    ("11a", "Total tax before deferred taxes. Add lines 7, 8, and 10"),
    ("11b", "Deferred tax on the corporation's share of undistributed earnings of a qualified electing fund"),
    ("11c", "Deferred LIFO recapture tax (section 1363(d))"),
    ("12", "Total tax. Subtract the sum of lines 11b and 11c from 11a. Enter here and on page 1, line 31"),
)

_KEYS = {k for k, _ in SCHEDULE_J_LINES}
# Inputs that are entered directly (1b..1z, 3, 5a..5f, 8, 9a..9z, 11b, 11c). Line 1a is computed from page 1 line 30.
ENTERED = frozenset(INPUT_1 + INPUT_5 + INPUT_9 + INPUT_OTHER)


class ScheduleJError(ValueError):
    """Raised for a line that is not on Schedule J, 1a through 12."""


def _m(value):
    return money(value) if isinstance(value, str) else money(str(value))


def _sum(values, keys):
    total = Decimal("0.00")
    for k in keys:
        if values.get(k) is None:
            return None
        total += _m(values[k])
    return total


def income_tax_line_1a(page1_line_30):
    """21% of page 1, line 30, rounded half up to cents; negative or zero taxable income gives zero."""
    if page1_line_30 is None:
        return None
    base = _m(page1_line_30)
    if base <= 0:
        return Decimal("0.00")
    return (base * CORPORATE_RATE).quantize(CENT, rounding=ROUND_HALF_UP)


def compute_schedule_j(values, *, page1_line_30=None, page1_line_31=None):
    """Return (lines, incomplete, checks). values maps printed entry lines to money; page1 inputs are optional."""
    unknown = [k for k in values if k not in _KEYS or k == "1a"]
    if unknown:
        raise ScheduleJError(f"Schedule J line {unknown[0]!r} is not an entry line; refusing it.")
    entries = dict(values)
    entries["1a"] = income_tax_line_1a(page1_line_30)
    incomplete = [k for k in ENTERED if entries.get(k) is None]
    out = {"1a": entries["1a"]}
    out["2"] = _sum(entries, ("1a",) + INPUT_1)
    out["4"] = None if out["2"] is None or entries.get("3") is None else out["2"] + _m(entries["3"])
    out["6"] = _sum(entries, INPUT_5)
    out["7"] = None if out["4"] is None or out["6"] is None else out["4"] - out["6"]
    out["10"] = _sum(entries, INPUT_9)
    out["11a"] = None if out["7"] is None or entries.get("8") is None or out["10"] is None \
        else out["7"] + _m(entries["8"]) + out["10"]
    out["12"] = None if out["11a"] is None or entries.get("11b") is None or entries.get("11c") is None \
        else out["11a"] - (_m(entries["11b"]) + _m(entries["11c"]))
    checks = []
    if page1_line_31 is not None and out["12"] is not None and _m(page1_line_31) != out["12"]:
        checks.append(f"Schedule J line 12 is {out['12']} but page 1 line 31 is {_m(page1_line_31)}.")
    return out, incomplete, checks
