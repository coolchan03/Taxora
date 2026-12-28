"""Schedule F (2024, 2025 and 2026) cash- and accrual-method farm income and expense arithmetic.

Income taxability/classification, inventory valuation, and partner-level
limitations are separate reviewed workpapers. This module computes the printed
cash- and accrual-method Schedule F arithmetic from reviewed line inputs.

Sources in the canonical 2025 IRS reference library:
  * Schedule F (Form 1040), SHA-256 c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09
  * Instructions for Schedule F, pp. 3-5 and 9, SHA-256
    857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2

tax_year=2024: f1040sf--2024.pdf and i1040sf--2024.pdf (data/irs-2024-pdf-sha256.json), same lines as 2025.
tax_year=2026: f1040sf--2026.pdf and i1040sf--2026.pdf (data/irs-2026-pdf-sha256.json): line 21b is vehicle loan
interest and 21c other interest; every other line and total is the same.
"""
from decimal import Decimal

from taxora.money import money
from taxora.source_registry import require_verified
from .diagnostics import refuse

FORM_SHA256 = "c6f7f19e1a4f5729515b2ac4604a06e0c2215043fdf94ad0f914f76396d7ec09"
INSTRUCTIONS_SHA256 = "857bfefc9895a944b2f0094f229a59ab49e8a7395b9fad18ce85387a2e65ece2"
ZERO = Decimal("0.00")
INCOME_LINES = ("1a", "1b", "2", "3a", "3b", "4a", "4b", "5a", "5b", "5c",
                "6a", "6b", "6d", "7", "8")
EXPENSE_LINES = tuple(map(str, range(10, 21))) + ("21a", "21b") + tuple(map(str, range(22, 32))) + tuple(
    f"32{letter}" for letter in "abcdef")
EXPENSE_LINES_BY_YEAR = {2024: EXPENSE_LINES, 2025: EXPENSE_LINES,
                         2026: EXPENSE_LINES[:13] + ("21c",) + EXPENSE_LINES[13:]}
# year: (form, instructions) SHA-256
HASHES = {2024: ("4ba210ab59eb6599663d8efe834a3b55240050268ba323c221ba4fec61a0e511",
                 "881a31e220101042a0b2c04a727aec7d246f5ea7404a4d232d3c82f7d978f486"),
          2025: (FORM_SHA256, INSTRUCTIONS_SHA256),
          2026: ("7f09a6b4d6bd6488a5be43a563cd22b7bbb9ac8f46211e5372521d5ac0a7ae47",
                 "4f1a636c7d132546e16fbf6257ae5224364832293b37bce186ca95875496bf4a")}
TAXABLE_PAIRS = (("3a", "3b"), ("4a", "4b"), ("5b", "5c"), ("6a", "6b"))


def _year(tax_year):
    if type(tax_year) is not int or tax_year not in HASHES:
        raise refuse('Schedule F', 'n/a', f"Schedule F is not built for tax year {tax_year!r}; use 2024, 2025 or 2026.", f"Schedule F is not built for tax year {tax_year!r}; use 2024, 2025 or 2026.")
    if tax_year == 2025:
        require_verified("f1040sf", 2025)
        require_verified("i1040sf", 2025)
    return EXPENSE_LINES_BY_YEAR[tax_year]


def _hashes(tax_year):
    return {f"form_1040_schedule_f_{tax_year}": HASHES[tax_year][0],
            f"instructions_schedule_f_{tax_year}": HASHES[tax_year][1]}


def _values(rows, allowed, label, *, signed=()):
    if type(rows) is not dict:
        raise refuse('Schedule F', 'n/a', f"Schedule F {label} inputs must be an object.", f"Schedule F {label} inputs must be an object.")
    unknown = set(rows) - set(allowed)
    if unknown:
        raise refuse('Schedule F', 'n/a', f"Unknown Schedule F {label} line(s): {', '.join(sorted(unknown))}.", f"Unknown Schedule F {label} line(s): {', '.join(sorted(unknown))}.")
    missing = set(allowed) - set(rows)
    if missing:
        raise refuse('Schedule F', 'see message', f"Missing Schedule F {label} line {sorted(missing)[0]}.", f"Missing Schedule F {label} line {sorted(missing)[0]}.")
    values = {}
    for line in allowed:
        try:
            value = money(rows[line])
        except ValueError as exc:
            raise refuse('Schedule F', 'see message', f"Invalid Schedule F line {line}: {exc}", f"Invalid Schedule F line {line}: {exc}") from None
        if line not in signed and value < ZERO:
            raise refuse('Schedule F', 'see message', f"Schedule F line {line} cannot be negative.", f"Schedule F line {line} cannot be negative.")
        values[line] = value
    return values


def compute_cash_method(*, income, expenses, tax_year=2025):
    """Compute cash-method Schedule F lines 1c, 9, 33 and 34.

    Amounts on source lines are explicitly supplied, including taxable amounts
    and tax classifications. Line 32f may be negative for capitalized
    preproductive period expenses, as allowed by the instructions.
    """
    expense_lines = _year(tax_year)
    inc = _values(income, INCOME_LINES, "income")
    exp = _values(expenses, expense_lines, "expense", signed={"32f"})
    for gross, taxable in TAXABLE_PAIRS:
        if inc[taxable] > inc[gross]:
            raise refuse('Schedule F', 'see message', f"Schedule F taxable line {taxable} cannot exceed gross line {gross}.", f"Schedule F taxable line {taxable} cannot exceed gross line {gross}.")
    line1c = inc["1a"] - inc["1b"]
    line9 = sum((line1c, inc["2"], inc["3b"], inc["4b"], inc["5a"], inc["5c"],
                 inc["6b"], inc["6d"], inc["7"], inc["8"]), ZERO)
    line33 = sum(exp.values(), ZERO)
    line34 = line9 - line33
    return {"form": "Schedule F (Form 1040)", "tax_year": tax_year,
            "method": "cash", "lines": {"1c": line1c, "9": line9, "33": line33, "34": line34},
            "partner_level_loss_review_required": line34 < ZERO,
            "source_hashes": _hashes(tax_year)}


def compute_accrual_method(*, income, expenses, inventory_method, tax_year=2025):
    """Compute accrual-method Schedule F Parts II and III, including lines 44-50."""
    expense_lines = _year(tax_year)
    income_lines = ("37", "38a", "38b", "39a", "39b", "40a", "40b", "40c",
                    "41", "42", "43", "45", "46", "48")
    inc = _values(income, income_lines, "accrual income")
    exp = _values(expenses, expense_lines, "expense", signed={"32f"})
    if type(inventory_method) is not str or inventory_method not in {
            "general", "unit_livestock_price", "farm_price"}:
        raise refuse('Schedule F', 'n/a', "Schedule F accrual inventory method must be reviewed as general, unit_livestock_price, or farm_price.", "Schedule F accrual inventory method must be reviewed as general, unit_livestock_price, or farm_price.")
    for gross, taxable in (("38a", "38b"), ("39a", "39b"), ("40b", "40c")):
        if inc[taxable] > inc[gross]:
            raise refuse('Schedule F', 'see message', f"Schedule F taxable line {taxable} cannot exceed gross line {gross}.", f"Schedule F taxable line {taxable} cannot exceed gross line {gross}.")
    line44 = sum((inc[line] for line in ("37", "38b", "39b", "40a", "40c", "41", "42", "43")), ZERO)
    line47 = inc["45"] + inc["46"]
    line49 = line47 - inc["48"]
    if line49 < ZERO and inventory_method == "general":
        raise refuse('Schedule F', 'n/a', "Schedule F ending inventory exceeds beginning inventory and purchases; review special inventory valuation method.", "Schedule F ending inventory exceeds beginning inventory and purchases; review special inventory valuation method.")
    if line49 < ZERO:
        line49 = -line49
        line50 = line44 + line49
    else:
        line50 = line44 - line49
    line33 = sum(exp.values(), ZERO)
    line34 = line50 - line33
    return {"form": "Schedule F (Form 1040)", "tax_year": tax_year,
            "method": "accrual", "lines": {"44": line44, "47": line47, "49": line49,
                                               "50": line50, "9": line50, "33": line33, "34": line34},
            "partner_level_loss_review_required": line34 < ZERO,
            "source_hashes": _hashes(tax_year)}
