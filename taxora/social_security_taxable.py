"""Taxable Social Security benefits: Publication 915 (2025), Worksheet 1.

Transcribed from https://www.irs.gov/pub/irs-prior/p915--2025.pdf (sha256
44c4053dab046c737e4eadff7cf8a8d23fe55d6147bde995c6055b55af6db22b), "Worksheet 1,
Figuring Your Taxable Benefits". Base amounts: $25,000 (single, HOH, QSS, MFS lived apart),
$32,000 (MFJ); adjustments $9,000 / $12,000. Percentages are applied with half-up
rounding to cents. Married filing separately while living with spouse uses a different
worksheet and is refused here. Review-only; no return output.
"""
from decimal import Decimal, ROUND_HALF_UP
from taxora.money import money
from taxora.diagnostics import DiagnosticError, make


class SocialSecurityError(DiagnosticError):
    pass


def _refused(line, message, fix):
    raise SocialSecurityError(make("blocker", "Form 1040", line, message, fix))


CENT = Decimal("0.01")


def _pct(value, rate):
    return (value * rate).quantize(CENT, rounding=ROUND_HALF_UP)


def taxable_benefits(benefits: str, status: str, other_income: str,
                     adjustments: str = "0.00", schedule1_adjustments: str = "0.00") -> str:
    """Return the taxable amount (Form 1040 line 6b) as a money string."""
    if status not in ("single", "hoh", "qss", "mfj", "mfs_apart"):
        _refused("6b", "This filing status requires a different Social Security worksheet.",
                 "Use Worksheet 2 or 3 for the selected filing status.")
    box5 = money(benefits)
    other = money(other_income)
    adj = money(adjustments)
    sch1 = money(schedule1_adjustments)
    for name, v in (("benefits", box5), ("other income", other), ("adjustments", adj),
                    ("Schedule 1 adjustments", sch1)):
        if v < 0:
            _refused("6b", f"{name} cannot be negative.",
                     "Enter a zero or positive reviewed amount.")

    base, adj_base = (Decimal("32000"), Decimal("12000")) if status == "mfj" else (Decimal("25000"), Decimal("9000"))

    line2 = _pct(box5, Decimal("0.50"))
    line6 = line2 + other + adj                  # line 2 + line 3 + line 4/5 items
    line7 = sch1
    if not line7 < line6:
        return "0.00"
    line8 = line6 - line7
    if not base < line8:
        return "0.00"
    line10 = line8 - base
    line12 = max(Decimal("0"), line10 - adj_base)
    line13 = min(line10, adj_base)
    line14 = _pct(line13, Decimal("0.50"))
    line15 = min(line2, line14)
    line16 = _pct(line12, Decimal("0.85"))
    line17 = line15 + line16
    line18 = _pct(box5, Decimal("0.85"))
    line19 = min(line17, line18)
    return f"{line19:.2f}"


def review_record(record):
    """Validate a reviewed Publication 915 Worksheet 1 record."""
    required = {"benefits", "status", "other_income", "adjustments", "schedule1_adjustments"}
    if not isinstance(record, dict) or set(record) != required:
        _refused("6b", "Social Security review requires the complete Worksheet 1 input set.",
                 "Provide benefits, filing status, other income, adjustments, and Schedule 1 adjustments.")
    return {"line6b": taxable_benefits(**record)}
