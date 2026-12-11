"""Form 8960 (2025), rough draft: Net Investment Income Tax for individuals (Part I lines 1-12, Part III
lines 13-17). Estates and trusts (Part III lines 18-21) are refused.

Defaults: caller supplies investment income lines 1, 2, 3, 4c, 5d, 6, 7 and deductions 9d and 10.
Threshold (line 14): $250,000 MFJ or qualifying surviving spouse, $125,000 MFS, $200,000 single/HOH
(i8960--2025.pdf, "Filing status / Threshold amount" table; f8960--2025.pdf prints no amounts on line 14).
Line 17 = line 16 x 3.8%.
Rough draft; no OpenTaxSolver routine for Form 8960 in the 2025 package (the package has a Form 8960 source
file for reference only; its values are not copied here).
"""
from decimal import Decimal, ROUND_HALF_UP

from taxora.money import money

THRESH = {"single": Decimal("200000"), "hoh": Decimal("200000"), "qss": Decimal("250000"),
          "mfj": Decimal("250000"), "mfs": Decimal("125000")}


class Form8960Error(ValueError):
    pass


def _amt(raw, label, neg=False):
    try:
        v = money(raw)
    except ValueError as exc:
        raise Form8960Error(f"Form 8960 {label}: {exc}") from None
    if v < 0 and not neg:
        raise Form8960Error(f"Form 8960 {label} cannot be negative.")
    return v


def net_investment_income(*, filing_status, line1="0.00", line2="0.00", line3="0.00", line4c="0.00",
                          line5d="0.00", line6="0.00", line7="0.00", line9d="0.00", line10="0.00",
                          line13_magi="0.00", entity="individual"):
    if entity != "individual":
        raise Form8960Error("Estates and trusts (Part III lines 18-21) are not built.")
    if filing_status not in THRESH:
        raise Form8960Error("Unsupported filing status for Form 8960.")
    l8 = sum((_amt(v, n, neg=True) for n, v in (("line 1", line1), ("line 2", line2), ("line 3", line3),
              ("line 4c", line4c), ("line 5d", line5d), ("line 6", line6), ("line 7", line7))), Decimal("0"))
    l11 = _amt(line9d, "line 9d") + _amt(line10, "line 10")
    l12 = l8 - l11
    l13 = _amt(line13_magi, "line 13 MAGI")
    l14 = THRESH[filing_status]
    l15 = max(Decimal("0"), l13 - l14)
    l16 = min(max(Decimal("0"), l12), l15)
    l17 = (l16 * Decimal("0.038")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    f = lambda d: f"{d:.2f}"
    return {"8": f(l8), "11": f(l11), "12": f(l12), "14": f(l14), "15": f(l15), "16": f(l16), "17": f(l17),
            "schedule2_line12": f(l17), "schema": "taxora/form8960-draft/2025", "rough_draft": True,
            "can_file": False}
