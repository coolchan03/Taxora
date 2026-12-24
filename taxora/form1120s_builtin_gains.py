"""Reviewed 2025 Schedule D (Form 1120-S) Part III built-in gains tax calculation.

Sources (read-only, references/federal/irs/2025):
  - f1120ssd--2025.pdf, Schedule D (Form 1120-S) Part III, lines 16-23 (printed captions and the
    rule for line 18: the smallest of line 16, line 17, or Schedule B line 8).
    SHA-256: 8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078.
  - i1120s--2025.pdf, Line 23b: "Enter the built-in gains tax from line 23 of Part III of Schedule D."
Inputs that need other schedules are caller-supplied and not derived here: line 16 (recognized built-in
gains less losses, with computation statement), line 17 (taxable income), Schedule B line 8,
line 19 (section 1374(b)(2) deduction) and line 22 (credit carryforwards from C corporation years).
Inputs derived by other schedules remain explicit caller-supplied amounts; this
function does not claim to compute recognized built-in gain, taxable income,
Schedule B line 8, the section 1374 deduction, or credit carryforwards.
Money is rounded to cents at line 21; the result feeds Form 1120-S line 23b.
"""

from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money
from taxora.source_registry import require_verified

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _amt(label, value) -> Decimal:
    if value is None:
        raise ValueError(f"Missing built-in gains input: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def built_in_gains_tax(*, line16, line17, schedule_b_line8, line19, line22, tax_year=2025) -> dict:
    """Compute Part III lines 18, 20-23 at the 21% corporate rate.

    tax_year 2024: Schedule D (Form 1120-S) (2024) Part III has the same lines 16-23 (compared 2026-12-24)."""
    if tax_year == 2024:
        from taxora.form1120_year_sources import business_source
        urls = {"Schedule D (Form 1120-S)": business_source("f1120ssd", 2024)["url"],
                "Instructions for Form 1120-S": business_source("i1120s", 2024)["url"]}
    elif tax_year == 2025:
        require_verified("f1120ssd", 2025)
        require_verified("i1120s", 2025)
        urls = None
    else:
        raise ValueError("Schedule D (Form 1120-S) Part III is built for 2024 and 2025 only.")
    with localcontext(arithmetic_context()):
        out = _built_in_gains_tax(line16=line16, line17=line17,
                                  schedule_b_line8=schedule_b_line8, line19=line19, line22=line22)
    if urls is not None:
        out.update(tax_year=2024, sources=urls)
    return out


def _built_in_gains_tax(*, line16, line17, schedule_b_line8, line19, line22) -> dict:
    l16 = _amt("line 16 net recognized built-in gain", line16)
    l17 = _amt("line 17 taxable income", line17)
    sb8 = _amt("Schedule B line 8", schedule_b_line8)
    l19 = _amt("line 19 section 1374(b)(2) deduction", line19)
    l22 = _amt("line 22 credit carryforwards", line22)
    if min(l16, l17, sb8, l19, l22) < ZERO:
        raise ValueError("Built-in gains inputs must be zero or positive.")
    l18 = min(l16, l17, sb8)
    l20 = max(l18 - l19, ZERO)
    l21 = (l20 * Decimal("0.21")).quantize(CENT, rounding=ROUND_HALF_UP)
    l23 = max(l21 - l22, ZERO)
    return {"18": l18, "20": l20, "21": l21, "22": l22, "23": l23,
            "line23b": l23, "tax_year": 2025,
            "sources": {"Schedule D (Form 1120-S)": require_verified("f1120ssd", 2025).url,
                        "Instructions for Form 1120-S": require_verified("i1120s", 2025).url}}
