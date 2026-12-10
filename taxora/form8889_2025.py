"""Form 8889 (2025), rough draft: HSA contributions and deduction (Part I lines 1-13) and distributions
(Part II lines 14a-21, the additional 20% tax on taxable distributions).

Printed amounts checked against f8889--2025.pdf: line 3 base limit $4,300 self-only / $8,550 family
(under 55). Default: caller supplies line 1 (coverage, Self-only or Family), line 2 contributions, line 3 limit,
line 4 Archer MSA, line 7 catch-up (age 55 and over, $1,000 per spouse, caller-supplied), line 9 employer
contributions, line 10 qualified funding distributions.
Line 13 deduction = line 12 (the printed instructions cap the deduction at the line 12 result).
Line 20 = lines 18 and 19 per the printed caption; line 21 = 10% of line 20 (Schedule 2).
Refused: separate HSAs between spouses (line 6 split), coverage type other than self-only or family.
Rough draft; no OpenTaxSolver routine for Form 8889 in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class Form8889Error(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8889Error(f"Form 8889 {label}: {exc}") from None
    if v < 0:
        raise Form8889Error(f"Form 8889 {label} cannot be negative.")
    return v


def hsa(*, coverage="self-only", line2_contributions="0.00", line3_limit=None, line4_archer="0.00",
        line7_catchup="0.00", line9_employer="0.00", line10_funding_dist="0.00", line14a_total_dist="0.00",
        line15_qualified_medical="0.00", line18_last_month="0.00", line19_funding_dist="0.00"):
    if coverage not in ("self-only", "family"):
        raise Form8889Error("Coverage must be self-only or family.")
    if line3_limit is None:
        line3_limit = "4300.00" if coverage == "self-only" else "8550.00"
    l2 = _amt(line2_contributions, "line 2")
    l3 = _amt(line3_limit, "line 3")
    l4 = _amt(line4_archer, "line 4")
    l5 = max(Decimal("0"), l3 - l4)
    l7 = _amt(line7_catchup, "line 7")
    l8 = l5 + l7
    l9 = _amt(line9_employer, "line 9")
    l10 = _amt(line10_funding_dist, "line 10")
    l11 = l9 + l10
    l12 = max(Decimal("0"), l8 - l11)
    l13 = max(Decimal("0"), min(l2, l12))
    l14a = _amt(line14a_total_dist, "line 14a")
    l15 = _amt(line15_qualified_medical, "line 15")
    l16 = max(Decimal("0"), l14a - l15)
    l18 = _amt(line18_last_month, "line 18")
    l19 = _amt(line19_funding_dist, "line 19")
    l20 = l18 + l19
    l21 = (l20 * Decimal("0.10")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    f = lambda d: f"{d:.2f}"
    return {"5": f(l5), "8": f(l8), "11": f(l11), "12": f(l12), "13": f(l13), "16": f(l16), "20": f(l20),
            "21": f(l21), "schedule1_line8f": f(l20), "schedule2_line21": f(l21),
            "schema": "taxora/form8889-draft/2025", "rough_draft": True, "can_file": False}
