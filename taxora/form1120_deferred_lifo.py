"""Form 1120 Schedule J line 11c: deferred LIFO recapture tax. ROUGH DRAFT.

Sources (read-only, references/federal/irs/2025):
  - i1120--2025.pdf, Instructions for Form 1120 (2025), "Line 11c. Deferred LIFO recapture tax":
    Step 1 tax on income including the LIFO recapture amount; Step 2 tax on the same income without it;
    Step 3 the difference is the LIFO recapture tax; Step 4 deferred amount = 75% of Step 3.
  - Schedule J line 1a rate: 21% of page 1 line 30 (already in taxora/form1120_chain.py).
Scope: the 21% flat rate and Schedule J tax only. Taxable income with and without the LIFO amount is
caller input (the instructions say to recompute Schedule J lines 1 through 10 both ways).
Line 11b (QEF deferred tax) is NOT drafted: its rule is in the Form 8621 instructions, which are not in
references/ (missing: f8621 / i8621 2025).
"""

from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money
from .diagnostics import refuse

CENT = Decimal("0.01")
RATE = Decimal("0.21")


def _tax(taxable_income: Decimal) -> Decimal:
    return max(taxable_income, Decimal("0.00")) * RATE


def deferred_lifo_recapture(*, taxable_income_with_recapture, taxable_income_without_recapture,
                            lifo_recapture_amount) -> dict:
    """Steps 1-4 for line 11c. Blank input refused. Rounds to cents at line 11c only."""
    for name, v in (("taxable income with LIFO recapture", taxable_income_with_recapture),
                    ("taxable income without LIFO recapture", taxable_income_without_recapture),
                    ("LIFO recapture amount", lifo_recapture_amount)):
        if v is None:
            raise refuse('Form 1120', '11c', f"Missing Form 1120 line 11c input: {name}.", f"Missing Form 1120 line 11c input: {name}.")
    with_ti = money(str(taxable_income_with_recapture) if isinstance(taxable_income_with_recapture, Decimal) else taxable_income_with_recapture)
    without_ti = money(str(taxable_income_without_recapture) if isinstance(taxable_income_without_recapture, Decimal) else taxable_income_without_recapture)
    recapture = money(str(lifo_recapture_amount) if isinstance(lifo_recapture_amount, Decimal) else lifo_recapture_amount)
    if recapture < 0:
        raise refuse('Form 1120', 'n/a', "LIFO recapture amount cannot be negative.", "LIFO recapture amount cannot be negative.")
    step1 = _tax(with_ti)
    step2 = _tax(without_ti)
    step3 = step1 - step2
    step4 = (step3 * Decimal("0.75")).quantize(CENT, rounding=ROUND_HALF_UP)
    return {"step1": step1, "step2": step2, "step3": step3, "line11c": step4}
