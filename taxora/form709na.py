"""Form 709-NA (2024 and 2025), nonresident not a citizen gift tax: Schedule A Part 4 and Part 2
lines 1-15a.

Sources (pinned): 2024 f709na--2024.pdf / i709na--2024.pdf page 1 and page 4 (annual exclusion
$18,000; $185,000 for a spouse who is not a U.S. citizen); 2025 f709na--2025.pdf / i709na--2025.pdf
(annual exclusion $19,000; $190,000 for a spouse who is not a U.S. citizen). No unified credit;
marital deduction only for a U.S. citizen spouse; Table for Computing Gift Tax has the same bands
as taxora.form709_tax.tentative_tax in both years. Each year uses only its own amounts.

The caller lists only gifts that are subject to U.S. gift tax. Present-interest gifts to one donee share one
exclusion. Refused: GST tax and QTIP or treaty positions (no entry for them), and prior gifts without a
reviewed Schedule B total. Not built: Schedules B-D item detail.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.form709_tax import tentative_tax
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, require_reviewed

FORM = "Form 709-NA"
EXCLUSION = {2024: Decimal("18000.00"), 2025: Decimal("19000.00")}
NONCITIZEN_SPOUSE_EXCLUSION = {2024: Decimal("185000.00"), 2025: Decimal("190000.00")}
EXCLUSION_2024 = EXCLUSION[2024]
EXCLUSION_2025 = EXCLUSION[2025]
NONCITIZEN_SPOUSE_EXCLUSION_2024 = NONCITIZEN_SPOUSE_EXCLUSION[2024]
NONCITIZEN_SPOUSE_EXCLUSION_2025 = NONCITIZEN_SPOUSE_EXCLUSION[2025]
RELATIONS = ("other", "us_citizen_spouse", "noncitizen_spouse", "charity")
SOURCES_2024 = {
    "f709na--2024.pdf": "44e92a88a6d54d3efaff44dfbe4a21b2df50c330d484633094309097ef62d6f3",
    "i709na--2024.pdf": "ed877ddbaede584df33e30a607eb1a90ae19f2a56bb7b24848d8e53b01a4a3b9",
}
SOURCES_2025 = {
    "f709na--2025.pdf": "ad5e6a81bca50e5759be92bd4ff7480599600a892d2a7ec7033f900345b16df0",
    "i709na--2025.pdf": "7346272a09f37da2431d269ba892acffd4569d94cc2a86a21f314ca6b4beb752",
}
SOURCES_BY_YEAR = {2024: SOURCES_2024, 2025: SOURCES_2025}
# The 2025 dict stays the module-level SOURCES for existing callers and pin tests.
SOURCES = SOURCES_2025


def gift_tax_return(*, gifts, prior_taxable_gifts="0", other_credits="0", foreign_tax_credit="0",
                    prepaid="0", reviewed, tax_year=2025):
    """gifts: list of {"donee", "value", "relation", "present_interest": bool}.
    ``tax_year`` is 2024 or 2025."""
    if type(tax_year) is not int or tax_year not in EXCLUSION:
        raise refuse(FORM, "Tax year", f"Form 709-NA is built for tax years 2024 and 2025, not {tax_year!r}.",
                     "Use tax year 2024 or 2025, whose official forms and instructions are pinned.")
    exclusion = EXCLUSION[tax_year]
    noncitizen_spouse_exclusion = NONCITIZEN_SPOUSE_EXCLUSION[tax_year]
    require_reviewed(FORM, "1", reviewed)
    donees = {}
    for g in gifts or ():
        name = str(g.get("donee") or "").strip()
        relation = g.get("relation")
        if not name or relation not in RELATIONS or not isinstance(g.get("present_interest"), bool):
            raise refuse(FORM, "Schedule A", "Each gift needs a donee, a relation and a present-interest answer.",
                         "Complete the gift list.")
        value = amount(FORM, "Schedule A(g)", "value of the gift", g.get("value"))
        d = donees.setdefault(name, {"relation": relation, "total": ZERO, "present": ZERO})
        if d["relation"] != relation:
            raise refuse(FORM, "Schedule A", "One donee has two different relations.", "Correct the gift list.")
        d["total"] += value
        if g["present_interest"]:
            d["present"] += value
    prior = amount(FORM, "2", "prior taxable gifts", prior_taxable_gifts)
    other = amount(FORM, "7", "other credits", other_credits)
    foreign = amount(FORM, "8", "foreign gift tax credit", foreign_tax_credit)
    paid = amount(FORM, "13", "prepayment", prepaid)
    cents = lambda v: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    with localcontext(arithmetic_context()):
        l1 = l2 = l4_marital = l5_marital = l7 = ZERO
        for d in donees.values():
            limit = noncitizen_spouse_exclusion if d["relation"] == "noncitizen_spouse" else exclusion
            excluded = min(d["present"], limit)
            l1 += d["total"]
            l2 += excluded
            if d["relation"] == "us_citizen_spouse":
                l4_marital += d["total"]
                l5_marital += excluded
            elif d["relation"] == "charity":
                l7 += d["total"] - excluded
        l3 = l1 - l2
        l6 = l4_marital - l5_marital
        l8 = l6 + l7
        l9 = l3 - l8
        current = l9
        total = current + prior
        tax_total, tax_prior = cents(tentative_tax(total, tax_year=tax_year)), cents(tentative_tax(prior, tax_year=tax_year))
        balance = tax_total - tax_prior
        credits = other + foreign
        l10 = max(balance - credits, ZERO)
    return {"filing_required": l3 > ZERO,
            "schedule_a_part4": {"1": l1, "2": l2, "3": l3, "4": l4_marital, "5": l5_marital, "6": l6,
                                 "7": l7, "8": l8, "9": l9, "10": ZERO, "11": current},
            "1": current, "2": prior, "3": total, "4": tax_total, "5": tax_prior, "6": balance, "7": other,
            "8": foreign, "9": credits, "10": l10, "11": ZERO, "12": l10, "13": paid,
            "14": max(l10 - paid, ZERO), "15a": max(paid - l10, ZERO), "tax_year": tax_year,
            "sources": dict(SOURCES_BY_YEAR[tax_year])}
