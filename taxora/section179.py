from taxora.diagnostics import refuse
"""Section 179 expense limits and phase-out, tax years 2024, 2025 and 2026.

Sources:
  * 2025: Instructions for Form 4562 (2025), "What's New" > "Section 179 deduction dollar
    limits" (https://www.irs.gov/instructions/i4562): maximum $2,500,000; reduced by the cost
    of section 179 property placed in service over $4,000,000; SUV cap $31,300;
    https://www.irs.gov/pub/irs-prior/i4562--2025.pdf sha256 5c1c95b7...
  * 2024: Instructions for Form 4562 (2024), "What's New" > "Section 179 deduction dollar
    limits" (https://www.irs.gov/pub/irs-prior/i4562--2024.pdf, sha256
    481c54f34347261dc50346c53cb0a6638344743f1c89bfd2d9212b30e9045529): for tax years
    beginning in 2024, maximum $1,220,000; reduced by the cost placed in service over
    $3,050,000; SUV cap $30,500.

  * 2026: Rev. Proc. 2025-32 section 4.24 (rp-25-32.pdf, sha256 e9ada115...):
    maximum $2,560,000; reduced by the cost placed in service over $4,090,000;
    SUV cap $32,000.

The 2025 constants stay exported for existing callers. Any year other than 2024,
2025 or 2026 raises, so no other year's limit is ever assumed.
"""
from decimal import Decimal

from taxora.money import money

TAX_YEAR = 2025
MAXIMUM = Decimal("2500000.00")
PHASE_OUT_THRESHOLD = Decimal("4000000.00")
SUV_LIMIT = Decimal("31300.00")
SOURCE = "irs-4562-instructions-2025"
LIMITS = {
    2024: (Decimal("1220000.00"), Decimal("3050000.00"), Decimal("30500.00"),
           "irs-4562-instructions-2024"),
    2025: (MAXIMUM, PHASE_OUT_THRESHOLD, SUV_LIMIT, SOURCE),
    2026: (Decimal("2560000.00"), Decimal("4090000.00"), Decimal("32000.00"),
           "irs-rev-proc-2025-32"),
}


def _year(tax_year: int) -> tuple:
    if type(tax_year) is not int or tax_year not in LIMITS:
        raise refuse('Form 4562', 'Section 179', f"Section 179 limits are pinned for 2024, 2025 and 2026 only; not {tax_year}.", 'Correct the value named in the message, then try again.')
    return LIMITS[tax_year]


def limit(tax_year: int, placed_in_service_cost) -> Decimal:
    """Maximum section 179 deduction after the phase-out. Cost is a money string or int."""
    maximum, threshold, _suv, _source = _year(tax_year)
    cost = money(placed_in_service_cost)
    if cost < 0:
        raise refuse('Form 4562', 'Section 179', "Cost placed in service cannot be negative.", 'Correct the value named in the message, then try again.')
    excess = max(Decimal("0.00"), cost - threshold)
    return max(Decimal("0.00"), maximum - excess)


def suv_cap(tax_year: int, elected) -> Decimal:
    """The section 179 election for an SUV is capped at the year's limit ($30,500 for 2024, $31,300 for 2025, $32,000 for 2026)."""
    _maximum, _threshold, suv, _source = _year(tax_year)
    amount = money(elected)
    if amount < 0:
        raise refuse('Form 4562', 'Section 179', "Elected amount cannot be negative.", 'Correct the value named in the message, then try again.')
    return min(amount, suv)
