"""Form 8959 (2025), rough draft: Additional Medicare Tax, Parts I-III, lines 1-24.

Printed captions and thresholds checked against f8959--2025.pdf (lines 5, 9, 15: $250,000 MFJ,
$125,000 MFS, $200,000 single/HOH/QSS). Rates 0.9% (lines 7, 13, 17) and 1.45% Medicare (line 21).
Defaults: caller supplies Form W-2 box 5, Form 4137 line 6 (line 2), Form 8919 line 6 (line 3),
Schedule SE line 6 (line 8), W-2 box 14 RRTA (line 14), and withholding (line 19, 23).
Line 18 total goes to Schedule 2 line 11; line 24 is the withholding credit amount.
Refused: MFS-specific wage splits beyond the printed threshold; statutory caller answers not supplied.
Rough draft; no OpenTaxSolver routine for Form 8959 in the 2025 package.
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

THRESH = {"single": Decimal("200000"), "hoh": Decimal("200000"), "qss": Decimal("200000"),
          "mfj": Decimal("250000"), "mfs": Decimal("125000")}


class Form8959Error(ValueError):
    pass


def _amt(raw, label):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8959Error(f"Form 8959 {label}: {exc}") from None
    if v < 0:
        raise Form8959Error(f"Form 8959 {label} cannot be negative.")
    return v


def _c(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def additional_medicare(*, filing_status, line1_w2_box5="0.00", line2_unreported_tips="0.00",
                        line3_form8919="0.00", line8_se_income="0.00", line14_rrta="0.00",
                        line19_medicare_withheld="0.00", line23_rrta_withheld="0.00"):
    if filing_status not in THRESH:
        raise Form8959Error("Unsupported filing status for Form 8959.")
    t = THRESH[filing_status]
    l1 = _amt(line1_w2_box5, "line 1")
    l2 = _amt(line2_unreported_tips, "line 2")
    l3 = _amt(line3_form8919, "line 3")
    l4 = l1 + l2 + l3
    l6 = max(Decimal("0"), l4 - t)
    l7 = _c(l6 * Decimal("0.009"))
    l8 = _amt(line8_se_income, "line 8")
    l10 = l4
    l11 = max(Decimal("0"), t - l10)
    l12 = max(Decimal("0"), l8 - l11)
    l13 = _c(l12 * Decimal("0.009"))
    l14 = _amt(line14_rrta, "line 14")
    l16 = max(Decimal("0"), l14 - t)
    l17 = _c(l16 * Decimal("0.009"))
    l18 = l7 + l13 + l17
    l19 = _amt(line19_medicare_withheld, "line 19")
    l20 = l1
    l21 = _c(l20 * Decimal("0.0145"))
    l22 = max(Decimal("0"), l19 - l21)
    l23 = _amt(line23_rrta_withheld, "line 23")
    l24 = l22 + l23
    f = lambda d: f"{d:.2f}"
    return {"4": f(l4), "6": f(l6), "7": f(l7), "11": f(l11), "12": f(l12), "13": f(l13), "16": f(l16),
            "17": f(l17), "18": f(l18), "21": f(l21), "22": f(l22), "24": f(l24),
            "schedule2_line11": f(l18), "withholding_credit": f(l24),
            "schema": "taxora/form8959-draft/2025", "rough_draft": True, "can_file": False}
