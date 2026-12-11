"""Form 4797 Part IV, recapture amounts under sections 179 and 280F(b)(2) (checklist 9.5 draft).

Source: references/federal/irs/2025/f4797--2025.pdf, Part IV lines 33-35 (column (a) Section 179,
column (b) Section 280F(b)(2)). Line 35 = line 33 minus line 34 for each column. Line 34 (recomputed
depreciation) is an explicit input from the instructions; not computed here. The printed line has no
floor, so the difference is returned as computed. Negative inputs are refused. Where line 35 reports
goes is in the instructions and is not decided here.
"""
from decimal import Decimal
from taxora.money import money


class Form4797Part4Error(ValueError):
    pass


def part4(*, line33_a="0", line34_a="0", line33_b="0", line34_b="0") -> dict:
    out = {}
    for col, l33, l34 in (("a", line33_a, line34_a), ("b", line33_b, line34_b)):
        v33 = money(l33)
        v34 = money(l34)
        for name, v in (("line 33", v33), ("line 34", v34)):
            if v < 0:
                raise Form4797Part4Error(f"Column ({col}) {name} cannot be negative.")
        out[f"line35_{col}"] = f"{(v33 - v34):.2f}"
    return out
