"""Form 1041-ES (2025): 2025 Estimated Tax Worksheet lines 1-17 and the 2025 Tax Rate Schedule.

Source (pinned, data/irs-2025-pdf-sha256.json): f1041es--2025.pdf (exemptions $600 estate, $300 simple trust,
$100 other trust, $5,100 qualified disability trust; rate schedule; lines 14a-16; under $1,000 note).

The 40-line capital gain worksheet is not built: with qualified dividends or net capital gain the caller
must enter the line 7 tax from that worksheet. Line 14b is the prior-year tax; the 110% rate applies when
prior-year AGI is over $150,000 and farming/fishing is under two thirds of gross income. Installment =
line 16 / 4, half-up to the cent; annualized installments are not built.
"""
from decimal import ROUND_HALF_UP, Decimal, localcontext

from taxora.diagnostics import refuse
from taxora.money import arithmetic_context
from taxora.niche_inputs import ZERO, amount, lines, require_reviewed

FORM = "Form 1041-ES"
CENT = Decimal("0.01")
EXEMPTIONS = {"estate": Decimal("600.00"), "simple-trust": Decimal("300.00"), "trust": Decimal("100.00"),
              "qdist": Decimal("5100.00")}
BRACKETS = ((Decimal("15650"), Decimal("3777"), Decimal("0.37")), (Decimal("11450"), Decimal("2307"), Decimal("0.35")),
            (Decimal("3150"), Decimal("315"), Decimal("0.24")), (Decimal("0"), Decimal("0"), Decimal("0.10")))
SOURCES = {
    "f1041es--2025.pdf": "acd29eebaf6c08f615eaf1fbbf971d0ff51c1e00f37fcc200e6cad9b36d65b76",
}


def rate_schedule(taxable):
    """2025 estate and trust tax on a taxable income, half-up to the cent."""
    for over, base, rate in BRACKETS:
        if taxable > over:
            return (base + rate * (taxable - over)).quantize(CENT, rounding=ROUND_HALF_UP)
    return ZERO


def estimated_tax(*, entity, entries, capital_gain_tax=None, has_capital_gain=False, prior_year_tax=None,
                  prior_year_agi="0", farmer_or_fisherman=False, reviewed):
    """entries: {"1","2","3","8","10","12","15"}. prior_year_tax is None when 2024 had no full 12-month return."""
    require_reviewed(FORM, "1", reviewed)
    if entity not in EXEMPTIONS:
        raise refuse(FORM, "4", "Entity type is missing.", "Choose " + ", ".join(EXEMPTIONS) + ".")
    e = lines(FORM, entries, ("1", "2", "3", "8", "10", "12", "15"))
    with localcontext(arithmetic_context()):
        l4 = EXEMPTIONS[entity]
        l5 = e["2"] + e["3"] + l4
        l6 = max(e["1"] - l5, ZERO)
        if has_capital_gain and l6 > ZERO:
            if capital_gain_tax is None:
                raise refuse(FORM, "7", "The capital gain worksheet is not built.",
                             "Enter the line 40 result from the 1041-ES capital gain worksheet.")
            l7 = min(amount(FORM, "7", "capital gain worksheet tax", capital_gain_tax), rate_schedule(l6))
        else:
            if capital_gain_tax is not None:
                raise refuse(FORM, "7", "A capital gain tax was entered without capital gain.", "Remove it.")
            l7 = rate_schedule(l6)
        l9 = l7 + e["8"]
        l11 = max(l9 - e["10"], ZERO)
        l13 = l11 + e["12"]
        ratio = Decimal(2) / Decimal(3) if farmer_or_fisherman else Decimal("0.90")
        l14a = (l13 * ratio).quantize(CENT, rounding=ROUND_HALF_UP)
        l14b = None
        if prior_year_tax is not None:
            prior = amount(FORM, "14b", "2024 tax", prior_year_tax)
            high = amount(FORM, "14b", "2024 AGI", prior_year_agi) > Decimal("150000") and not farmer_or_fisherman
            l14b = (prior * Decimal("1.10")).quantize(CENT, rounding=ROUND_HALF_UP) if high else prior
        l14c = l14a if l14b is None else min(l14a, l14b)
        l16 = max(l14c - e["15"], ZERO)
        required = l13 - e["15"] >= Decimal("1000") and l16 > ZERO
        l17 = (l16 / 4).quantize(CENT, rounding=ROUND_HALF_UP) if required else ZERO
    return {**e, "4": l4, "5": l5, "6": l6, "7": l7, "9": l9, "11": l11, "13": l13, "14a": l14a,
            "14b": l14b, "14c": l14c, "16": l16, "17": l17, "payments_required": required,
            "sources": dict(SOURCES)}
