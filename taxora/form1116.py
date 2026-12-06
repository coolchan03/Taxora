"""Form 1116 (2025), foreign tax credit, one country, passive category only.

Lines 17-24 follow the printed 2025 Instructions for Form 1116 (i1116--2025.pdf, Lines 17-24):
line 19 is line 17 divided by line 18, shown to four decimals and capped at 1; line 20 is the
regular tax (Form 1040 line 16 plus Schedule 2 line 1z, less any Form 4972 tax, supplied by the
caller as us_tax_before_credit); line 21 is line 20 times line 19; line 24 is the smaller of
line 14 (foreign taxes paid) and line 21. Any excess is a carryover.

Caller supplies, and this module does not compute: foreign-source gross income and the
foreign-source taxable income on line 17 after allocated expenses and apportioned standard
deduction (caller determination; not checked here), total taxable income on line 18, and
foreign taxes paid on line 14 after any reduction on line 12. Refused: the de minimis case
(creditable taxes of $300 or less, $600 joint), other categories, multiple countries,
prior-year carryovers (line 25 onward), and the section 960 increase on line 22.
Review-only.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

ZERO = Decimal("0")
DE_MINIMIS = Decimal("300")


class Form1116Error(ValueError):
    pass


def _amount(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form1116Error(f"Form 1116 {label}: {exc}") from None
    if v < 0:
        raise Form1116Error(f"Form 1116 {label} cannot be negative.")
    return v


def credit(*, foreign_source_taxable_income, total_taxable_income, us_tax_before_credit,
           foreign_taxes_paid, filing_status="single"):
    """Return printed Form 1116 lines 14, 17-21, 24 and the carryover to next year as cent strings."""
    if filing_status not in ("single", "mfj", "mfs", "hoh", "qss"):
        raise Form1116Error("Unsupported filing status for Form 1116.")
    taxes = _amount(foreign_taxes_paid, "line 14 foreign taxes paid")
    if taxes <= DE_MINIMIS:
        raise Form1116Error("Creditable taxes of $300 or less (de minimis) are not computed here; "
                            "use the de minimis rule instead of Form 1116.")
    line17 = _amount(foreign_source_taxable_income, "line 17 foreign-source taxable income")
    line18 = _amount(total_taxable_income, "line 18 total taxable income")
    line20 = _amount(us_tax_before_credit, "line 20 U.S. tax")
    if line18 == 0:
        line19 = ZERO
    elif line17 > line18:
        line19 = Decimal("1")
    else:
        line19 = (line17 / line18).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP)
    line21 = (line20 * line19).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    line24 = min(taxes, line21)
    return {"14": f"{taxes:.2f}", "17": f"{line17:.2f}", "18": f"{line18:.2f}",
            "19": f"{line19:.4f}", "20": f"{line20:.2f}", "21": f"{line21:.2f}",
            "24": f"{line24:.2f}", "carryover_to_next_year": f"{(taxes - line24):.2f}"}
