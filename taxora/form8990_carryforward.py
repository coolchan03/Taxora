"""Form 8990 (2025, Rev. 12-2025) disallowed business interest carryforward across years (checklist 10.4/10.5
item 75 draft). Corporate and individual non-pass-through core only; no partnership or S corporation items.

Source: references/federal/irs/2025/f8990--2025.pdf Part I captions: line 2 (carryforward from prior years),
line 5 = lines 1 through 4, line 25 = lines 23 + 24, line 26 (adjusted taxable income times applicable percentage,
percentage from instructions: explicit input here), line 29 = lines 26 + 27 + 28, line 31 = line 5 minus line 29
(zero if negative, "Carryforward"). The next year's line 2 is this year's line 31.
Interpretation: line 30 (allowed deduction) is taken as the smaller of line 5 and line 29; the printed caption is
"see instructions" and the instruction text is not transcribed here. Expiry: none (indefinite carryforward is
not stated in the pinned text and is not modeled).
"""
from decimal import Decimal
from taxora.money import money


class Form8990Error(ValueError):
    pass


def roll(years, *, carryforward_in="0.00") -> dict:
    """years: ordered list of dicts with keys line1, line3, line4, line23, line24, line28, adjusted_taxable_income,
    applicable_percentage (decimal string such as "0.30" from the instructions). Returns per-year lines and the
    carryforward out of the last year."""
    carry = money(carryforward_in)
    if carry < 0:
        raise Form8990Error("Carryforward in cannot be negative.")
    out = []
    for y in years:
        l1 = money(y.get("line1", "0.00"))
        l3 = money(y.get("line3", "0.00"))
        l4 = money(y.get("line4", "0.00"))
        l23 = money(y.get("line23", "0.00"))
        l24 = money(y.get("line24", "0.00"))
        l28 = money(y.get("line28", "0.00"))
        ati = money(y["adjusted_taxable_income"])
        pct = Decimal(str(y["applicable_percentage"]))
        if pct < 0 or pct > 1:
            raise Form8990Error("Applicable percentage must be between 0 and 1 (from the instructions).")
        for name, v in (("line 1", l1), ("line 3", l3), ("line 4", l4), ("line 23", l23), ("line 24", l24),
                        ("line 28", l28)):
            if v < 0:
                raise Form8990Error(f"{name} cannot be negative.")
        l2 = carry
        l5 = l1 + l2 + l3 + l4
        l25 = l23 + l24
        l26 = (ati * pct).quantize(Decimal("0.01"))
        l27 = l25
        l29 = l26 + l27 + l28
        l30 = min(l5, l29)
        l31 = max(Decimal("0"), l5 - l29)
        out.append({"line2": f"{l2:.2f}", "line5": f"{l5:.2f}", "line25": f"{l25:.2f}", "line26": f"{l26:.2f}",
                    "line29": f"{l29:.2f}", "line30": f"{l30:.2f}", "line31": f"{l31:.2f}"})
        carry = l31
    return {"years": out, "carryforward_out": f"{carry:.2f}"}
