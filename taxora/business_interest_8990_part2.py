"""Form 8990 Part II (partnership pass-through excess items), lines 32-37 (2025). Draft.

Source (read-only): references/federal/irs/2025/f8990--2025.pdf, Part II lines 32-37 (Rev. 12-2025 text):
  32 excess business interest expense = line 31 (from Section IV);
  33 = max(0, line 5 - (line 4 + line 25));  34 = max(0, line 26 - line 33);
  35 = line 34 / line 26 (0 when line 26 is 0);  36 = line 35 x line 22;
  37 = max(0, line 25 - (lines 1 + 2 + 3)).
Line 1-3 and line 4/25 amounts are caller inputs (the line 1-3 components are not inferred here).
Exact Decimal money.
"""
from decimal import Decimal

from taxora.money import money
from taxora.source_registry import require_verified

FORM = "Form 8990 Part II"
ZERO = Decimal("0.00")


def part2_partnership(*, line1, line2, line3, line4, line5, line22, line25, line26, line31) -> dict:
    require_verified("f8990", 2025)
    require_verified("i8990", 2025)
    amounts = [money(str(v)) for v in (line1, line2, line3, line4, line5, line22, line25, line26, line31)]
    if min(amounts) < ZERO:
        raise ValueError("Form 8990 Part II input amounts must be nonnegative.")
    l1, l2, l3, l4, l5, l22, l25, l26, l31 = amounts
    l32 = l31
    l33 = max(l5 - (l4 + l25), ZERO)
    l34 = max(l26 - l33, ZERO)
    if l26 == ZERO:
        l35 = Decimal("0")
    else:
        l35 = (l34 / l26).quantize(Decimal("0.0001"))
    l36 = (l35 * l22).quantize(Decimal("0.01"))
    l37 = max(l25 - (l1 + l2 + l3), ZERO)
    return {"32": l32, "33": l33, "34": l34, "35": l35, "36": l36, "37": l37}
