"""Form 706-NA (Rev. August 2025), estate of a nonresident not a citizen: Part IV and Part II (2025 deaths).

Sources (pinned, data/irs-2025-pdf-sha256.json): f706na--2025.pdf; i706na--2025.pdf (filing threshold
$60,000 of U.S. assets plus adjusted taxable gifts and specific exemption; line 7 unified credit: the
smaller of line 6 or $13,000, or for a section 2209 U.S. territory citizen the greater of $13,000 and
$46,800 times the U.S. share of the gross estate, reduced by credit already allowed against gift tax;
line 8 state death tax formula; lines 4 and 5 use the Table A unified rate schedule).

The tentative tax uses taxora.form709_tax.tentative_tax (Table A). Part IV line 6 = line 4 x line 1 /
line 3, half-up to the cent. Refused: treaty unified credit, deaths outside 2025, a supplemental figure
for lines 9-11 above line 8, and line 4 above line 3. Entered: marital/charitable deduction (line 7),
credits (Part II 9-11), GST tax (14) and earlier payments (16). Not built: Part III and Part V listings
and Schedules.
"""
import datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.form709_tax import tentative_tax
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 706-NA"
THRESHOLD = Decimal("60000.00")
UNIFIED_CREDIT = Decimal("13000.00")
TERRITORY_CREDIT = Decimal("46800.00")
SOURCES = {
    "f706na--2025.pdf": "dc473e87cb1659cfcb4c7a9ae9ac2c00c05e702b0f3225c62e9da256a497358d",
    "i706na--2025.pdf": "5385db6d73835f724453376b1658ede187e780f507773f92c6752e12be296bf2",
}


def nonresident_estate_tax(*, date_of_death, us_gross_estate, outside_gross_estate="0", expenses="0",
                           charitable_marital="0", state_death_tax_paid="0", assets_subject_to_state_tax="0",
                           gifts="0", specific_exemption="0", territory_citizen=False,
                           credit_used_on_gifts="0", part2=None, reviewed):
    require_reviewed(FORM, "1", reviewed)
    try:
        died = datetime.date.fromisoformat(str(date_of_death))
    except ValueError:
        raise refuse(FORM, "6", "Date of death must be YYYY-MM-DD.", "Enter the date.")
    if died.year != 2025:
        raise refuse(FORM, "6", "Only 2025 deaths are built.", "Use the Taxora version for that year.")
    us = amount(FORM, "IV-1", "U.S. gross estate", us_gross_estate)
    outside = amount(FORM, "IV-2", "outside gross estate", outside_gross_estate)
    exp = amount(FORM, "IV-4", "expenses, debts and losses", expenses)
    cm = amount(FORM, "IV-7", "charitable and marital deduction", charitable_marital)
    state_paid = amount(FORM, "IV-8", "state death taxes paid", state_death_tax_paid)
    subject = amount(FORM, "IV-8", "assets subject to state death taxes", assets_subject_to_state_tax)
    gift = amount(FORM, "2", "taxable gifts", gifts)
    exemption = amount(FORM, "2", "specific exemption", specific_exemption)
    used = amount(FORM, "7", "credit used against gift tax", credit_used_on_gifts)
    p = lines(FORM, part2, ("9", "10", "11", "14", "16"))
    with localcontext(arithmetic_context()):
        cents = lambda v: v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        total = us + outside
        if exp > total:
            raise refuse(FORM, "IV-4", "Deductions are more than the entire gross estate.", "Check line 4.")
        if subject > us:
            raise refuse(FORM, "IV-8", "Assets subject to state tax exceed the U.S. gross estate.", "Check the values.")
        l6 = cents(exp * us / total) if total else ZERO
        l8 = cents(subject * state_paid / us) if us else ZERO
        l9 = l6 + cm + l8
        taxable = max(us - l9, ZERO)
        line3 = taxable + gift
        l4, l5 = cents(tentative_tax(line3)), cents(tentative_tax(gift))
        l6tax = l4 - l5
        maximum = UNIFIED_CREDIT
        if territory_citizen and total:
            maximum = max(UNIFIED_CREDIT, cents(TERRITORY_CREDIT * us / total))
        l7 = min(l6tax, max(maximum - used, ZERO))
        l8tax = l6tax - l7
        l12 = p["9"] + p["10"] + p["11"]
        if l12 > l8tax:
            raise refuse(FORM, "12", "Credits are more than the tax on line 8.", "Apply each credit limit first.")
        l13 = l8tax - l12
        l15 = l13 + p["14"]
    return {"filing_required": us + gift + exemption > THRESHOLD,
            "part4": {"1": us, "2": outside, "3": total, "4": exp, "6": l6, "7": cm, "8": l8, "9": l9, "10": taxable},
            "1": taxable, "2": gift, "3": line3, "4": l4, "5": l5, "6": l6tax, "7": l7, "8": l8tax,
            "9": p["9"], "10": p["10"], "11": p["11"], "12": l12, "13": l13, "14": p["14"], "15": l15,
            "16": p["16"], "17": max(l15 - p["16"], ZERO), "18a": max(p["16"] - l15, ZERO),
            "sources": dict(SOURCES)}
