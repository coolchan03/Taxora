"""2025 Form 1125-A cost-of-goods-sold arithmetic (lines 1-8).

The 2024 revision is the form applicable for 2025. Inventory valuation and
section 263A classification remain reviewed inputs; this module computes only
the printed component total and ending-inventory subtraction.
Official PDF SHA-256: 447270f7a058c5b8e3f3e31853bf2bf97470ccc0f5f07359fbcd5ec6a23be5c2.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

ZERO = Decimal("0.00")
FIELDS = {"line1": "line 1 beginning inventory", "line2": "line 2 purchases",
          "line3": "line 3 cost of labor", "line4": "line 4 additional section 263A costs",
          "line5": "line 5 other costs", "line7": "line 7 ending inventory"}


def _required(key, value):
    if value is None:
        raise refuse('Form 1125A', 'n/a', f"Missing Form 1125-A input: {FIELDS[key]}.", f"Missing Form 1125-A input: {FIELDS[key]}.")
    try:
        result = money(value)
    except ValueError as exc:
        raise refuse('Form 1125A', 'n/a', f"Invalid Form 1125-A {FIELDS[key]}: {exc}", f"Invalid Form 1125-A {FIELDS[key]}: {exc}") from None
    if result < ZERO:
        raise refuse('Form 1125A', 'n/a', f"Form 1125-A {FIELDS[key]} cannot be negative.", f"Form 1125-A {FIELDS[key]} cannot be negative.")
    return result


def cost_of_goods_sold(*, line1, line2, line3, line4, line5, line7):
    """Compute Form 1125-A lines 6 and 8; all printed cost inputs are required."""
    values = {key: _required(key, value) for key, value in
              (("line1", line1), ("line2", line2), ("line3", line3),
               ("line4", line4), ("line5", line5), ("line7", line7))}
    line6 = sum((values[key] for key in ("line1", "line2", "line3", "line4", "line5")), ZERO)
    if values["line7"] > line6:
        raise refuse('Form 1125A', '7', "Form 1125-A line 7 ending inventory cannot exceed line 6 total costs.", "Form 1125-A line 7 ending inventory cannot exceed line 6 total costs.")
    return {"6": line6, "8": line6 - values["line7"]}
