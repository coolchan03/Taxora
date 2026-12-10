"""Form 8995 (2025), rough draft: simplified Qualified Business Income Deduction, lines 2-17.

Printed captions checked against f8995--2025.pdf. Caller supplies the per-business QBI total (line 2,
from the Part I table of line 1 rows), the prior-year loss carryforward (line 3, a negative amount),
REIT and PTP income (line 6) and its carryforward (line 7), line 11 taxable income before QBI, and line 12
net capital gain plus qualified dividends.
- Line 4 = line 2 + line 3 (zero if negative); line 5 = 20% of line 4.
- Line 8 = line 6 + line 7 (zero if negative); line 9 = 20% of line 8.
- Line 10 = line 5 + line 9; line 13 = line 11 - line 12 (zero if negative); line 14 = 20% of line 13.
- Line 15 = smaller of line 10 or line 14: the deduction for Form 1040 line 13.
- Line 16 = line 2 + line 3 if that is negative, else zero; line 17 is the REIT/PTP carryforward the same way.
Defaults (rough draft): this simplified path applies. Refused: specified service trades or businesses above the
threshold (Form 8995-A applies there) are not checked here; caller must answer that the simplified path applies.
Rough draft; the 2025 package has no OpenTaxSolver routine for Form 8995, so no cross-check.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money


class Form8995Error(ValueError):
    pass


def _amt(raw, label, neg_ok=False):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8995Error(f"Form 8995 {label}: {exc}") from None
    if v < 0 and not neg_ok:
        raise Form8995Error(f"Form 8995 {label} cannot be negative.")
    return v


def _c(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def simplified_qbi(*, line2_qbi, line3_loss_cf="0.00", line6_reit_ptp="0.00", line7_reit_cf="0.00",
                   line11_taxable_before_qbi, line12_net_cg_qualified_div="0.00",
                   specified_service_above_threshold=False):
    if specified_service_above_threshold:
        raise Form8995Error("Specified service trade or business above the threshold: use Form 8995-A.")
    l2 = _amt(line2_qbi, "line 2", neg_ok=True)
    l3 = _amt(line3_loss_cf, "line 3", neg_ok=True)
    if l3 > 0:
        raise Form8995Error("Form 8995 line 3 is a loss carryforward and must be entered as zero or a loss.")
    l4 = max(Decimal("0"), l2 + l3)
    l5 = _c(l4 * Decimal("0.20"))
    l6 = _amt(line6_reit_ptp, "line 6", neg_ok=True)
    l7 = _amt(line7_reit_cf, "line 7", neg_ok=True)
    l8 = max(Decimal("0"), l6 + l7)
    l9 = _c(l8 * Decimal("0.20"))
    l10 = l5 + l9
    l11 = _amt(line11_taxable_before_qbi, "line 11")
    l12 = _amt(line12_net_cg_qualified_div, "line 12")
    l13 = max(Decimal("0"), l11 - l12)
    l14 = _c(l13 * Decimal("0.20"))
    l15 = min(l10, l14)
    l16 = min(Decimal("0"), l2 + l3)
    l17 = min(Decimal("0"), l6 + l7)
    f = lambda d: f"{d:.2f}"
    return {"4": f(l4), "5": f(l5), "8": f(l8), "9": f(l9), "10": f(l10), "13": f(l13), "14": f(l14),
            "15": f(l15), "16": f(l16), "17": f(l17), "form1040_line13": f(l15),
            "schema": "taxora/form8995-draft/2025", "rough_draft": True, "can_file": False}
