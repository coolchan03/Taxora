"""Form 709 annual gift exclusion by donee (2025). Draft.

Source (read-only): references/federal/irs/2025/i709--2025.pdf, "Annual Exclusion":
  - annual gift exclusion for 2025 is $19,000 per donee;
  - the exclusion applies only to present-interest gifts; future-interest gifts are not
    excluded and must be reported even if under $19,000.
Refused, not built: gifts to a spouse (marital rules), non-citizen spouse ($190,000 exclusion),
split gifts, and any gift whose interest type is not stated.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 709"
ANNUAL_EXCLUSION_2025 = Decimal("19000.00")
ZERO = Decimal("0.00")


def excluded_by_donee(gifts) -> dict:
    """gifts: list of dicts with donee, amount, interest ('present'|'future'), spouse (bool).

    Returns {donee: {'total_gifts', 'excluded', 'taxable_gifts'}}, one entry per donee.
    """
    totals = {}
    for g in gifts:
        if g.get("spouse"):
            raise refuse(FORM, 'n/a', "Gifts to a spouse are not built; refusing.", "Gifts to a spouse are not built; refusing.")
        interest = g.get("interest")
        if interest not in ("present", "future"):
            raise refuse(FORM, 'n/a', "Each gift must state present or future interest; refusing.", "Each gift must state present or future interest; refusing.")
        donee = g.get("donee")
        if not donee:
            raise refuse(FORM, 'n/a', "Each gift must name the donee; refusing.", "Each gift must name the donee; refusing.")
        amt = money(str(g.get("amount")))
        if amt < ZERO:
            raise refuse(FORM, 'n/a', "Gift amounts must not be negative.", "Gift amounts must not be negative.")
        t = totals.setdefault(donee, {"present": ZERO, "future": ZERO})
        t[interest] += amt
    out = {}
    for donee, t in totals.items():
        present_excl = min(t["present"], ANNUAL_EXCLUSION_2025)
        total = t["present"] + t["future"]
        out[donee] = {"total_gifts": total, "excluded": present_excl,
                      "taxable_gifts": total - present_excl}
    return out
