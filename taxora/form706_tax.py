"""Form 706 Part 2 tax computation, lines 1 through 12 (2025). Draft.

Sources (read-only, references/federal/irs/2025):
  - f706--2025.pdf, Part 2 Tax Computation, lines 1-12 (printed captions below).
  - i706--2025.pdf: Table A unified rate schedule (same bands as the Form 709 gift table);
    2025 basic exclusion amount $13,990,000 and basic credit amount $5,541,800.
Line 10 (adjustment to applicable credit) is capped at $6,000 by the form; a larger input is refused.
Inputs needed from the caller (not inferred): gross estate less exclusion (line 1), deductions
(line 2), state death tax deduction (3b), adjusted taxable gifts (4), total gift tax (7),
exclusion amounts (9a-9c). Schedules, Part 5 and Part 6 (DSUE) are not built.
"""
from decimal import Decimal

from taxora.form709_tax import tentative_tax
from taxora.money import money
from .diagnostics import refuse

FORM = "Form 706"
ZERO = Decimal("0.00")
LINE10_CAP = Decimal("6000.00")
BASIC_EXCLUSION_2025 = Decimal("13990000.00")


def _amt(key, inputs):
    if key not in inputs or inputs[key] is None:
        raise refuse(FORM, 'see message', f"Missing Form 706 line {key}; enter 0 if none.", f"Missing Form 706 line {key}; enter 0 if none.")
    return money(str(inputs[key]))


def estate_tax(inputs: dict) -> dict:
    l1 = _amt("1", inputs)
    l2 = _amt("2", inputs)
    l3a = l1 - l2
    l3b = _amt("3b", inputs)
    l3c = l3a - l3b
    l4 = _amt("4", inputs)
    l5 = l3c + l4
    l6 = tentative_tax(l5)
    l7 = _amt("7", inputs)
    l8 = l6 - l7
    l9a = _amt("9a", inputs)
    l9b = _amt("9b", inputs)
    l9c = _amt("9c", inputs)
    l9d = l9a + l9b + l9c
    l9e = tentative_tax(l9d)
    l10 = _amt("10", inputs)
    if l10 < ZERO or l10 > LINE10_CAP:
        raise refuse(FORM, '10', "Form 706 line 10 must be between 0 and $6,000.", "Form 706 line 10 must be between 0 and $6,000.")
    l11 = l9e - l10
    l12 = max(l8 - l11, ZERO)
    return {"3c": l3c, "5": l5, "6": l6, "8": l8, "9d": l9d, "9e": l9e,
            "11": l11, "12": l12}
