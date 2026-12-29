"""Form 709 annual gift exclusion by donee (2024 and 2025).

Sources (pinned):
  - 2025: references/federal/irs/2025/i709--2025.pdf, "Annual Exclusion": $19,000 per donee.
  - 2024: references/federal/irs/2024/i709--2024.pdf page 1 and page 4, "Annual Exclusion":
    $18,000 per donee (noncitizen spouse $185,000, additional $167,000; not built here).
  - The exclusion applies only to present-interest gifts; future-interest gifts are not
    excluded and must be reported even if under the year's limit.
Each year uses only its own amount; another year is refused.
Refused, not built: gifts to a spouse (marital rules), non-citizen spouse exclusion,
split gifts, and any gift whose interest type is not stated.
"""
from decimal import Decimal

from taxora.money import money
from .diagnostics import refuse

FORM = "Form 709"
ANNUAL_EXCLUSION_2024 = Decimal("18000.00")
ANNUAL_EXCLUSION_2025 = Decimal("19000.00")
ANNUAL_EXCLUSION = {2024: ANNUAL_EXCLUSION_2024, 2025: ANNUAL_EXCLUSION_2025}
ZERO = Decimal("0.00")


def annual_exclusion(tax_year=2025):
    if type(tax_year) is not int or tax_year not in ANNUAL_EXCLUSION:
        raise refuse(FORM, "Tax year", f"Form 709 annual exclusion is built for tax years 2024 and 2025, not {tax_year!r}.",
                     "Use tax year 2024 or 2025, whose official instructions are pinned.")
    return ANNUAL_EXCLUSION[tax_year]


def excluded_by_donee(gifts, tax_year=2025) -> dict:
    """gifts: list of dicts with donee, amount, interest ('present'|'future'), spouse (bool).

    Returns {donee: {'total_gifts', 'excluded', 'taxable_gifts'}}, one entry per donee.
    """
    limit = annual_exclusion(tax_year)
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
        present_excl = min(t["present"], limit)
        total = t["present"] + t["future"]
        out[donee] = {"total_gifts": total, "excluded": present_excl,
                      "taxable_gifts": total - present_excl}
    return out
