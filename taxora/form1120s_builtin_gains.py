"""Form 1120-S line 23b: built-in gains tax from Schedule D (Form 1120-S), Part III lines 16-23.

Sources (read-only, references/federal/irs/2025):
  - f1120ssd--2025.pdf, Schedule D (Form 1120-S) Part III, lines 16-23 (printed captions and the
    rule for line 18: the smallest of line 16, line 17, or Schedule B line 8).
    SHA-256: 8fdd83e437cd27eb1a7fe9095973304171d48c3d82dba130a15864333c76a078.
  - i1120s--2025.pdf, Line 23b: "Enter the built-in gains tax from line 23 of Part III of Schedule D."
Inputs that need other schedules are caller-supplied and not derived here: line 16 (recognized built-in
gains less losses, with computation statement), line 17 (taxable income), Schedule B line 8,
line 19 (section 1374(b)(2) deduction) and line 22 (credit carryforwards from C corporation years).
Blank input is refused. Money rounded to cents at line 23 only.
"""

from decimal import Decimal, ROUND_HALF_UP, localcontext

from taxora.money import arithmetic_context, money

CENT = Decimal("0.01")
ZERO = Decimal("0.00")


def _amt(label, value) -> Decimal:
    if value is None:
        raise ValueError(f"Missing built-in gains input: {label}.")
    if isinstance(value, Decimal):
        value = str(value)
    return money(value)


def built_in_gains_tax(*, line16, line17, schedule_b_line8, line19="0.00", line22="0.00") -> dict:
    """Schedule D (1120-S) Part III lines 16-23."""
    with localcontext(arithmetic_context()):
        return _built_in_gains_tax(line16=line16, line17=line17,
                                  schedule_b_line8=schedule_b_line8, line19=line19, line22=line22)


def _built_in_gains_tax(*, line16, line17, schedule_b_line8, line19, line22) -> dict:
    l16 = _amt("line 16 net recognized built-in gain", line16)
    l17 = _amt("line 17 taxable income", line17)
    sb8 = _amt("Schedule B line 8", schedule_b_line8)
    l19 = _amt("line 19 section 1374(b)(2) deduction", line19)
    l22 = _amt("line 22 credit carryforwards", line22)
    if min(l16, l17, sb8) < 0 or l19 < 0 or l22 < 0:
        raise ValueError("Built-in gains inputs must be zero or positive.")
    l18 = min(l16, l17, sb8)
    l20 = max(l18 - l19, ZERO)
    l21 = (l20 * Decimal("0.21")).quantize(CENT, rounding=ROUND_HALF_UP)
    l23 = max(l21 - l22, ZERO)
    return {"18": l18, "20": l20, "21": l21, "22": l22, "23": l23}
