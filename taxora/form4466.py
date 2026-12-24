"""Form 4466 (Rev. December 2025), Corporation Application for Quick Refund of Overpayment of Estimated
Tax: lines 1-8a, and the section 6655(h) excessive amount once the return is filed.

Sources (pinned): f4466--2025.pdf and i4466--2025.pdf (Rev. December 2025).
  3 = 1 + 2; 4 = total tax from the return (Form 1120 Schedule J, or the applicable return's total tax);
  6 = 5a (personal holding company tax included on line 4) + 5b (estimated refundable fuel tax credit);
  7 = 4 - 6; 8a = 3 - 7. The corporation is eligible only if line 8a is at least 10% of line 7 and at
  least $500 ("Otherwise, do not file this form"). Filed after the tax year ends, before the return,
  and by the return's original due date (an extension doesn't extend it).
  Excessive refund or credit (i4466, section 6655(h)): the smaller of the refund or credit, or the
  income tax liability shown on the return (section 6425(c)) less (the estimated tax paid less the
  refund or credit). The IRS figures and bills the addition to tax on it.
"""
from decimal import Decimal

from taxora.money import money

ZERO = Decimal("0.00")
RETURN_TYPES = ("1120", "1120-C", "1120-F", "1120-L", "1120-PC", "other")


def _amt(label, value):
    if value is None:
        raise ValueError(f"Missing Form 4466 {label}; enter 0 if none.")
    amount = money(value if isinstance(value, (str, int)) else str(value))
    if amount < ZERO:
        raise ValueError(f"Form 4466 {label} can't be negative.")
    return amount


def form4466(*, return_type, other_form=None, line1, line2="0", line4, line5a="0", line5b="0", reviewed):
    """return_type: one of RETURN_TYPES; "other" needs other_form (for example "990-T", "1120-REIT", or an
    S corporation's "1120-S" for protective estimated payments in its first year)."""
    if reviewed is not True:
        raise ValueError("Form 4466 requires an explicitly reviewed input set.")
    if return_type not in RETURN_TYPES:
        raise ValueError("Form 4466 type of return must be one of " + ", ".join(RETURN_TYPES) + ".")
    if (return_type == "other") != bool(other_form):
        raise ValueError("Form 4466: give other_form (the form number) only with the Other box.")
    l1, l2, l4 = _amt("line 1", line1), _amt("line 2", line2), _amt("line 4", line4)
    l5a, l5b = _amt("line 5a", line5a), _amt("line 5b", line5b)
    if l5a > l4:
        raise ValueError("Form 4466 line 5a is the part of line 4 that is personal holding company tax.")
    l3 = l1 + l2
    l6 = l5a + l5b
    l7 = l4 - l6
    l8a = l3 - l7
    eligible = l8a >= Decimal("500") and l8a * 10 >= l7
    return {"return_type": return_type, "other_form": other_form, "1": l1, "2": l2, "3": l3, "4": l4,
            "5a": l5a, "5b": l5b, "6": l6, "7": l7, "8a": l8a if eligible else None,
            "overpayment": l8a, "eligible": eligible,
            "note": None if eligible else "Line 8a must be at least 10% of line 7 and at least $500; don't file."}


def excessive_amount(*, refund_or_credit, liability_on_return, estimated_tax_paid):
    """Section 6655(h): the smaller of the refund or credit, or the return's income tax liability
    (section 6425(c)) over the estimated tax paid less the refund or credit (never below 0)."""
    r = _amt("refund or credit", refund_or_credit)
    liability = _amt("income tax liability on the return", liability_on_return)
    paid = _amt("estimated tax paid", estimated_tax_paid)
    if r > paid:
        raise ValueError("Form 4466 refund or credit can't be more than the estimated tax paid.")
    return max(min(r, liability - (paid - r)), ZERO)
