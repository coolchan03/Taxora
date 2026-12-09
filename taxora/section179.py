"""Section 179 expense limits and phase-out, tax year 2025 only.

Source: Instructions for Form 4562 (2025), "What's New" > "Section 179 deduction dollar
limits" (https://www.irs.gov/instructions/i4562):
  * For tax years beginning in 2025, the maximum section 179 expense deduction is $2,500,000.
  * The limit is reduced by the amount by which the cost of section 179 property placed in
    service during the tax year exceeds $4,000,000.
  * Sport utility vehicles placed in service in 2025: no more than $31,300 may be elected.

Only 2025 is pinned. Any other year raises, so no other year's limit is ever assumed.
"""
from decimal import Decimal

from taxora.money import money
from taxora.diagnostics import DiagnosticError, make

TAX_YEAR = 2025
MAXIMUM = Decimal("2500000.00")
PHASE_OUT_THRESHOLD = Decimal("4000000.00")
SUV_LIMIT = Decimal("31300.00")
SOURCE = "irs-4562-instructions-2025"


class Section179Error(DiagnosticError, ValueError):
    """Backward-compatible structured refusal for invalid Form 4562 inputs."""


def _refused(line, message, fix):
    raise Section179Error(make("blocker", "Form 4562", line, message, fix))


def _year(tax_year: int) -> None:
    if tax_year != TAX_YEAR:
        _refused("Part I", f"Section 179 limits are pinned for {TAX_YEAR} only; not {tax_year}.",
                 f"Select tax year {TAX_YEAR} or provide a reviewed rule package for this year.")


def limit(tax_year: int, placed_in_service_cost) -> Decimal:
    """Maximum section 179 deduction after the phase-out. Cost is a money string or int."""
    _year(tax_year)
    cost = money(placed_in_service_cost)
    if cost < 0:
        _refused("1", "Cost placed in service cannot be negative.",
                 "Enter a nonnegative cost from the reviewed fixed-asset workpaper.")
    excess = max(Decimal("0.00"), cost - PHASE_OUT_THRESHOLD)
    return max(Decimal("0.00"), MAXIMUM - excess)


def suv_cap(tax_year: int, elected) -> Decimal:
    """The section 179 election for an SUV is capped at $31,300."""
    _year(tax_year)
    amount = money(elected)
    if amount < 0:
        _refused("3", "Elected amount cannot be negative.",
                 "Enter a nonnegative Section 179 election amount.")
    return min(amount, SUV_LIMIT)

def review_record(record):
    """Validate and calculate a reviewed 2025 Section 179 record."""
    if not isinstance(record, dict) or set(record) != {"tax_year", "placed_in_service_cost", "suv_elected"}:
        raise Section179Error(make("blocker", "Form 4562", "Part I",
            "Section 179 review requires tax_year, placed_in_service_cost and suv_elected fields.",
            "Provide exactly the reviewed Section 179 inputs."))
    return {"limit": str(limit(record["tax_year"], record["placed_in_service_cost"])),
            "suv_cap": str(suv_cap(record["tax_year"], record["suv_elected"]))}
